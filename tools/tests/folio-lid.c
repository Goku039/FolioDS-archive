// Exercise the actual evdev polling loop without a device or a running game.
#define _GNU_SOURCE
#include <assert.h>
#include <sys/ioctl.h>
#include <unistd.h>
#include <linux/input.h>
static int live, event = -1, last = -1, transitions;
static ssize_t sample(int fd, void *buf, size_t len) {
    assert(fd == 42 && len >= sizeof(struct input_event));
    if (event < 0) return -1;
    *(struct input_event *)buf = (struct input_event){ .type = EV_SW, .code = SW_LID, .value = event };
    event = -1;
    return sizeof(struct input_event);
}
static int query(int fd, unsigned long op, unsigned long *st) {
    assert(fd == 42 && op == EVIOCGSW(sizeof *st));
    if (live < 0) return -1;
    *st = (unsigned long)live << SW_LID;
    return sizeof *st;
}
#define read sample
#define ioctl query
#include "lid.c"
void dsflip_log(const char *fmt, ...) {}
void dsflip_control(int c, int on) { assert(c == 99 && last != on); last = on; transitions++; }
void menu_home(void) { assert(0); }
static void poll_lid(int change, int status) {
    event = change;
    live = status;
    next_check = 0;
    lid_poll();
}
int main(void) {
    inited = 1;
    lid_fd = 42;
    hinge = 99;
    poll_lid(-1, 1);
    assert(!transitions);
    poll_lid(1, 1);
    poll_lid(-1, -1);
    poll_lid(-1, 1);
    assert(closed && transitions == 1);
    poll_lid(-1, 0);  // missed release during an input grab
    poll_lid(0, 0);   // late event must not release twice
    assert(!closed && transitions == 2);
    for (int i = 0; i < 100; i++) {
        poll_lid(1, 1);
        poll_lid(0, 0);
    }
    assert(!closed && transitions == 202);
    puts("Lid polling passed");
}
