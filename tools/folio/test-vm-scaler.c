/* Compile on the host with a standard Linux C compiler. No device access. */
#define _GNU_SOURCE
#include <assert.h>
#include <fcntl.h>
#include <linux/input.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <sys/ioctl.h>
#include <unistd.h>
#ifdef NDEBUG
#error This test requires assertions
#endif

typedef struct { int hdisplay, vdisplay; } Mode;
typedef struct { int count_modes; Mode *modes; } drmModeConnector;
typedef struct { void *map; unsigned pitch; } dbuf;
typedef struct { int w, h, writing; dbuf b[2]; } stex;
static stex T[6];
#define LOG(...) ((void)0)
static int steps;
static void dsflip_control(int b, int down)
{
    assert(b == 1024 + 16 && down == (steps == 0));
    ++steps;
}
void menu_home(void) { assert(steps == 2); ++steps; }

static ssize_t fake_read(int fd, void *out, size_t length)
{
    static const struct input_event events[] = {
        {.type = EV_KEY, .code = KEY_RIGHT, .value = 1},
        {.type = EV_KEY, .code = KEY_RIGHT, .value = 2},
        {.type = EV_KEY, .code = KEY_RIGHT, .value = 0},
        {.type = EV_KEY, .code = KEY_ESC, .value = 1},
        {.type = EV_KEY, .code = KEY_ESC, .value = 0}
    };
    static unsigned pos;
    assert(fd == 42 && length == sizeof events[0]);
    if (pos == sizeof events / sizeof events[0]) return -1;
    memcpy(out, &events[pos++], length);
    return length;
}
#define open(path, flags) ((void)(path), (void)(flags), 42)
#define ioctl(fd, cmd, buf) ((int)strlen(strcpy(buf, "QEMU Virtio Keyboard")))
#define close(fd) ((void)(fd))
#define read fake_read
#include "../../buildroot/package/superdrastic/vm/vm.inc"
#undef open
#undef ioctl
#undef close
#undef read

static uint32_t panel[768][1040];
static void check(unsigned index, unsigned scale)
{
    stex *s = &T[index];
    s->w = 1024 / scale;
    s->h = 768 / scale;
    s->writing = 1;
    s->b[1] = (dbuf){ panel, sizeof panel[0] };
    memset(panel, 0xa5, sizeof panel);
    for (int i = 0; i < s->w*s->h; ++i)
        vm_pixels[index][i] = (index << 24) + i;
    vm_expand(s);
    for (unsigned y = 0; y < 768; ++y) {
        for (unsigned x = 0; x < 1024; ++x)
            assert(panel[y][x] == (index << 24) + y/scale*s->w + x/scale);
        for (unsigned x = 1024; x < 1040; ++x) assert(panel[y][x] == 0xa5a5a5a5u);
    }
    printf("PASS texture %u, %dx%d, integer scale %u, all pixels and pitch padding\n",
           index, s->w, s->h, scale);
}
int main(void)
{
    Mode modes[] = {{1280, 800}, {1024, 600}, {1024, 768}};
    drmModeConnector c = {2, modes};
    assert(vm_mode(&c) == -1);
    c.count_modes = 3;
    assert(vm_mode(&c) == 2);
    puts("PASS explicit panel selection and unsupported mode rejection");
    vm_input();
    vm_input();
    assert(steps == 3);
    puts("PASS right, key repeat suppression, release and menu");
    check(0, 4);
    check(5, 2);
    return 0;
}
