/* Only built into the VM variant. virtio-gpu requires full-size scanout.
 * Keep the source pitch and dimensions that DraStic expects. */
static uint32_t vm_pixels[6][512 * 384];

static int vm_mode(drmModeConnector *c) {
    for (int j = 0; j < c->count_modes; j++)
        if (c->modes[j].hdisplay == 1024 && c->modes[j].vdisplay == 768) return j;
    return -1;
}

static void vm_expand(stex *s) {
    dbuf *b = &s->b[s->writing];
    const uint32_t *src = vm_pixels[s - T];
    const unsigned scale = 1024 / s->w;
    for (int y = 0; y < s->h; y++) {
        uint32_t *row = (uint32_t *)((char *)b->map + y * scale * b->pitch);
        if (scale == 2) {
            for (int x = 0; x < s->w; x++) row[2*x] = row[2*x+1] = *src++;
        } else {
            for (int x = 0; x < s->w; x++)
                row[4*x] = row[4*x+1] = row[4*x+2] = row[4*x+3] = *src++;
        }
        for (unsigned n = 1; n < scale; n++)
            memcpy((char *)row + n * b->pitch, row, 1024 * sizeof(*row));
    }
}

/* DraStic polls SDL in game. The pause menu has its own event loop.
 * Use the same physical key map in both and never feed menu presses to the game. */
void menu_home(void);
int folio_vm_button(int *button_out, int *down_out) {
    static int keyfd = -2;
    if (keyfd == -2) {
        keyfd = -1;
        for (unsigned i = 0; i < 32; i++) {
            char path[64], name[128] = {0};
            snprintf(path, sizeof path, "/dev/input/event%u", i);
            int f = open(path, O_RDONLY | O_NONBLOCK | O_CLOEXEC);
            if (f < 0) continue;
            if (ioctl(f, EVIOCGNAME(sizeof name - 1), name) > 0 && strcasestr(name,"keyboard")) {
                keyfd = f;
                LOG("[vm] input %s on %s\n", name, path);
                break;
            }
            close(f);
        }
    }
    struct input_event ev;
    if (keyfd < 0) return 0;
    while (read(keyfd, &ev, sizeof ev) == sizeof ev) {
        if (ev.type != EV_KEY || ev.value > 1) continue;
        int button;
        switch (ev.code) {
        case KEY_ESC: case KEY_H: button = 10; break;
        case KEY_ENTER: button = 1; break;
        case KEY_BACKSPACE: button = 0; break;
        case KEY_X: button = 2; break;
        case KEY_Y: button = 3; break;
        case KEY_S: button = 9; break;
        case KEY_SPACE: button = 8; break;
        case KEY_LEFT: button = 15; break;
        case KEY_RIGHT: button = 16; break;
        case KEY_UP: button = 13; break;
        case KEY_DOWN: button = 14; break;
        case KEY_L: button = 4; break;
        case KEY_R: button = 5; break;
        default: continue;
        }
        *button_out = button;
        *down_out = ev.value;
        return 1;
    }
    return 0;
}

static void vm_input(void) {
    int button, down;
    while (folio_vm_button(&button, &down)) {
        if (button == 10) {
            if (!down) menu_home();
            return;
        }
        dsflip_control(1024 + button, down);
    }
}
