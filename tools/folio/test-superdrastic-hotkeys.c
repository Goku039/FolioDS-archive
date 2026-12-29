// Run under AArch64 with the installed library, SDL2 and a disposable config/drastic.cfg.
// Exercise the actual menu handler and event queue without opening a display or a game.
#include <assert.h>
#include <dlfcn.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/wait.h>
#include <unistd.h>
#ifdef NDEBUG
#error Tests require assertions
#endif

static int (*menu_event)(void *), (*resume_poll)(void *);
static void (*resume_frame)(void);
static uint8_t event[56];

static void button(int b, int down, int eaten) {
    uint32_t type = down ? 0x603 : 0x604;
    memset(event, 0, sizeof event);
    memcpy(event, &type, sizeof type);
    event[12] = b;
    event[13] = down;
    assert(menu_event(event) == eaten);
}

static void state_event(int b, int down) {
    uint32_t type;
    assert(resume_poll(event) == 1);
    memcpy(&type, event, sizeof type);
    assert(type == (down ? 0x603u : 0x604u));
    assert(event[12] == b && event[13] == down);
}

static void chord(int shoulder, int release_f_first) {
    button(10, 1, 1);
    button(shoulder, 1, 0);
    if (release_f_first) button(10, 0, 1);
    button(shoulder, 0, 0);
    if (!release_f_first) button(10, 0, 1);
    for (int i = 0; i <= 40; ++i) {
        assert(!resume_poll(event));
        resume_frame();
    }
}

int main(int argc, char **argv) {
    assert(argc == 4);
    setenv("DSFLIP_IN_GAME", "1", 1);
    unsetenv("DSFLIP_RESUME_FILE");
    void *sdl = dlopen("libSDL2-2.0.so.0", RTLD_NOW | RTLD_GLOBAL);
    if (!sdl) { fprintf(stderr, "%s\n", dlerror()); return 1; }
    void *lib = dlopen(argv[1], RTLD_NOW);
    if (!lib) { fprintf(stderr, "%s\n", dlerror()); return 1; }
    void (*resume_start)(void) = dlsym(lib, "resume_start");
    menu_event = dlsym(lib, "menu_event");
    resume_poll = dlsym(lib, "resume_poll");
    resume_frame = dlsym(lib, "resume_frame");
    assert(menu_event && resume_poll && resume_frame && resume_start);
    setenv("DSFLIP_RESUME_ON_QUIT", "0", 1);
    resume_start();
    // A deliberate quit must reach the launcher as success. A hard kill
    // looks identical to a crash to the runner, even when requested.
    int (*quit)(void) = dlsym(lib, "resume_quit");
    void (*no_save)(void) = dlsym(lib, "resume_quit_nosave");
    int (*combo)(int *, int *, int *, int *) = dlsym(lib, "resume_exit_combo");
    void (*saw)(const void *) = dlsym(lib, "resume_saw_event");
    assert(quit && no_save && combo && saw);
    for (int action = 0; action < 4; ++action) {
        pid_t pid = fork();
        assert(pid >= 0);
        if (!pid) {
            if (action == 0) quit();
            else if (action == 1) no_save();
            else {
                int start, select, menu, other;
                assert(combo(&start, &select, &menu, &other) && select >= 0 && menu >= 0);
                uint32_t down = 0x603;
                memcpy(event, &down, sizeof down);
                event[12] = start; saw(event);
                event[12] = action == 2 ? select : menu; saw(event);
                usleep(550000);
                resume_frame();
            }
            _exit(99);
        }
        int status;
        assert(waitpid(pid, &status, 0) == pid);
        assert(WIFEXITED(status) && WEXITSTATUS(status) == 0);
    }
    puts("PASS SuperDrastic menu quit, quit without saving and both exit chords");
    for (int i = 0; i < 8; ++i) {
        chord(5, i % 2);
        chord(4, i % 2);
        for (int b = 4; b <= 5; ++b) {
            button(b, 1, 0);
            button(b, 0, 0);
            assert(!resume_poll(event));
        }
    }
    // Drive the library's real file hooks as DraStic would, using distinct
    // synthetic v14 streams. No ROM, emulator process or real state needed.
    int (*load)(const char *, const char *, const char *, const char *) = dlsym(lib, "resume_menu_load");
    int (*save)(const char *, const char *, const char *) = dlsym(lib, "resume_menu_save");
    int (*busy)(void) = dlsym(lib, "resume_menu_busy");
    int (*commit)(const char *, const char *) = dlsym(lib, "rename");
    FILE *(*read_state)(const char *, const char *) = dlsym(lib, "fopen");
    // Test-only input encoder. The private libraries statically link the
    // decompressor and have no reason to export zlib's encoder.
    void *zlib = dlopen("libz.so.1", RTLD_NOW | RTLD_LOCAL);
    if (!zlib) { fprintf(stderr, "%s\n", dlerror()); return 1; }
    int (*pack)(unsigned char *, unsigned long *, const unsigned char *, unsigned long) = dlsym(zlib, "compress");
    assert(load && save && busy && commit && read_state && pack && !busy());
    assert(!dlsym(lib, "resume_hotkey_state"));
    char dir[] = "slots-XXXXXX";
    assert(mkdtemp(dir));
    char path[8][100], tmp[100], original[100];
    snprintf(tmp, sizeof tmp, "%s/write.tmp", dir);
    snprintf(original, sizeof original, "%s/native_0.dss", dir);
    static unsigned char pixels[256*192*2], data[8][2048], actual[2048];
    unsigned long sizes[8];
    for (int i=0; i<8; ++i) {
        snprintf(path[i], sizeof path[i], "%s/test_%d.dss", dir, i);
        memset(pixels, i+1, sizeof pixels);
        memcpy(data[i], "DraStic-SaveState", 17);
        data[i][32]=14;
        sizes[i]=sizeof data[i]-0x44;
        assert(pack(data[i]+0x44, &sizes[i], pixels, sizeof pixels)==0);
        data[i][64]=sizes[i]&255;
        data[i][65]=sizes[i]>>8;
        sizes[i]+=0x44;
    }
    for (int i=0; i<=8; ++i) {
        // Try to overwrite slot 4 with a truncated state on the last pass.
        int n=i==8?3:i;
        assert(save(path[n], NULL, NULL)==0 && busy());
        assert(load(path[n],NULL,NULL,NULL)<0);
        state_event(atoi(argv[2]), 1);
        FILE *fp=fopen(tmp,"wb");
        size_t len=i==8?43:sizes[n];
        assert(fp && fwrite(data[n],1,len,fp)==len && fclose(fp)==0);
        int result=commit(tmp,original);
        if (i==8) {
            assert(result<0);
        } else assert(result==0);
        for (int j=0; j<40; ++j) resume_frame();
        state_event(atoi(argv[2]), 0);
        assert(!busy() && !resume_poll(event) && access(original,F_OK)!=0);
        if (i==8) {
            assert(load(tmp,NULL,NULL,NULL)==-2);
            assert(unlink(tmp)==0);
        }
    }
    for (int i=0; i<8; ++i) {
        int n=(5*i+3)%8;
        assert(load(path[n],NULL,NULL,NULL)==0 && busy());
        state_event(atoi(argv[3]), 1);
        FILE *fp=read_state(original,"rb");
        assert(fp && fread(actual,1,sizeof actual,fp)==sizes[n] && !ferror(fp) && fclose(fp)==0);
        assert(!memcmp(actual,data[n],sizes[n]));
        for (int j=0; j<40; ++j) resume_frame();
        state_event(atoi(argv[3]), 0);
        assert(!busy() && !resume_poll(event));
    }
    for (int i=0; i<8; ++i) assert(unlink(path[i])==0);
    assert(rmdir(dir)==0);
    printf("PASS %s plain shoulders, no F states, eight independent slots, incomplete overwrite rejected, save %s load %s\n",
           argv[1], argv[2], argv[3]);
}
