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

static void chord(int shoulder, int expected, int release_f_first) {
    button(10, 1, 1);
    button(shoulder, 1, 1);
    if (release_f_first) button(10, 0, 1);
    button(shoulder, 0, 1);
    if (!release_f_first) button(10, 0, 1);
    state_event(expected, 1);
    for (int i = 0; i < 40; ++i) {
        assert(!resume_poll(event));
        resume_frame();
    }
    state_event(expected, 0);
    assert(!resume_poll(event));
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
        chord(5, atoi(argv[2]), i % 2);
        chord(4, atoi(argv[3]), i % 2);
        for (int b = 4; b <= 5; ++b) {
            button(b, 1, 0);
            button(b, 0, 0);
            assert(!resume_poll(event));
        }
    }
    // A menu save already owns the controls. Neither shortcut may queue another action.
    int (*menu_save)(const char *, const char *, const char *) = dlsym(lib, "resume_menu_save");
    int (*busy)(void) = dlsym(lib, "resume_menu_busy");
    void (*hotkey)(int) = dlsym(lib, "resume_hotkey_state");
    assert(menu_save && busy && hotkey && !busy());
    assert(menu_save("fixture.dss", NULL, NULL) == 0 && busy());
    hotkey(0);
    hotkey(1);
    state_event(atoi(argv[2]), 1);
    for (int i = 0; i < 40; ++i) resume_frame();
    state_event(atoi(argv[2]), 0);
    assert(!resume_poll(event));
    printf("PASS %s F+R -> %s, F+L -> %s, both release orders and plain shoulders (8 cycles), busy save guard\n", argv[1], argv[2], argv[3]);
}
