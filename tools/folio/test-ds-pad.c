// Synthetic RG DS Plus gamepad for the isolated QEMU boot test only.
// The host sends button numbers in SDL order via a FIFO in the guest.
#include <linux/uinput.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <fcntl.h>

static void must(int result) {
    if (result < 0) {
        perror("virtual pad");
        exit(1);
    }
}

int main(void) {
    static const int buttons[] = {
        BTN_SOUTH, BTN_EAST, BTN_NORTH, BTN_WEST, BTN_TL, BTN_TR, BTN_TL2, BTN_TR2,
        BTN_SELECT, BTN_START, BTN_MODE, BTN_THUMBL, BTN_THUMBR,
        BTN_DPAD_UP, BTN_DPAD_DOWN, BTN_DPAD_LEFT, BTN_DPAD_RIGHT
    };
    const int count = sizeof buttons / sizeof buttons[0];
    const int fd = open("/dev/uinput", O_WRONLY);
    must(fd);
    must(ioctl(fd, UI_SET_EVBIT, EV_KEY));
    must(ioctl(fd, UI_SET_EVBIT, EV_ABS));
    struct uinput_user_dev d = {0};
    strcpy(d.name, "Folio QA pad");
    d.id.bustype = BUS_USB;
    d.id.vendor = 0x1234;
    d.id.product = 0x1010;
    d.id.version = 1;
    for (int i = 0; i < count; ++i) must(ioctl(fd, UI_SET_KEYBIT, buttons[i]));
    for (int i = 0; i < 2; ++i) {
        must(ioctl(fd, UI_SET_ABSBIT, i));
        d.absmin[i] = -32767;
        d.absmax[i] = 32767;
    }
    if (write(fd, &d, sizeof d) != sizeof d) return 1;
    must(ioctl(fd, UI_DEV_CREATE));
    puts("pad ready");
    fflush(stdout);
    int button, value;
    while (scanf("%d%d", &button, &value) == 2) {
        if (button == -1 && value >= 0 && value <= 5000) {
            usleep(value * 1000);
            continue;
        }
        if (button < 0 || button >= count || (value != 0 && value != 1)) return 2;
        struct input_event events[2] = {
            {.type = EV_KEY, .code = buttons[button], .value = value},
            {.type = EV_SYN, .code = SYN_REPORT}
        };
        if (write(fd, events, sizeof events) != sizeof events) return 1;
    }
    return 0;
}
