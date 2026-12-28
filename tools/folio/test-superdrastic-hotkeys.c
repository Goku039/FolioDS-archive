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
    // Supply only enough synthetic data to exercise the slot loader's input
    // routing. No emulator is running and no real save is opened.
    int (*menu_load)(const char *, const char *, const char *, const char *) = dlsym(lib, "resume_menu_load");
    int (*compress_state)(unsigned char *, unsigned long *, const unsigned char *, unsigned long) = dlsym(lib, "compress");
    assert(menu_load && compress_state);
    static unsigned char screen[256*192*2];
    unsigned char header[0x44] = "DraStic-SaveState", packed[1024];
    unsigned long bytes = sizeof packed;
    assert(compress_state(packed, &bytes, screen, sizeof screen) == 0);
    header[32] = 14;
    header[64] = bytes & 255;
    header[65] = bytes >> 8;
    char path[] = "slot-test-XXXXXX";
    int fd = mkstemp(path);
    assert(fd >= 0 && write(fd, header, sizeof header) == sizeof header);
    assert(write(fd, packed, bytes) == (ssize_t)bytes && close(fd) == 0);
    pid_t reader = fork();
    assert(reader >= 0);
    if (!reader) {
        assert(menu_load(path, NULL, NULL, NULL) == 0);
        state_event(atoi(argv[3]), 1);
        for (int i = 0; i < 40; ++i) resume_frame();
        state_event(atoi(argv[3]), 0);
        assert(!resume_poll(event));
        _exit(0);
    }
    int result;
    assert(waitpid(reader, &result, 0) == reader && unlink(path) == 0);
    assert(WIFEXITED(result) && WEXITSTATUS(result) == 0);
    // The slot menu still sends a save to its configured button.
    int (*menu_save)(const char *, const char *, const char *) = dlsym(lib, "resume_menu_save");
    int (*busy)(void) = dlsym(lib, "resume_menu_busy");
    assert(menu_save && busy && !busy());
    assert(!dlsym(lib, "resume_hotkey_state"));
    assert(menu_save("fixture.dss", NULL, NULL) == 0 && busy());
    state_event(atoi(argv[2]), 1);
    for (int i = 0; i < 40; ++i) resume_frame();
    state_event(atoi(argv[2]), 0);
    assert(!resume_poll(event));
    printf("PASS %s no F shoulder states, plain shoulders, both release orders, menu save %s load %s\n", argv[1], argv[2], argv[3]);
}
