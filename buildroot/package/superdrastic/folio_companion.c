/* Folio DS companion presenter for SuperDrastic. MIT. */
#include "folio_companion.h"
#include "bcomp.h"
#include "bovl.h"
#include <pthread.h>
#include <stdlib.h>
#include <stdio.h>
#include <string.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <time.h>

extern int drastic_memory_fd(void);
extern void dsflip_log(const char *, ...);
extern int dsflip_companion_canvas(uint32_t **pixels, int *pitch, int *w, int *h);
extern void dsflip_menu_show(int panel, int slot);

static bovl_shm *ov;
static bcomp_producer game;
static bovl_icon icon;
static bovl_rect view, hit;
static pthread_mutex_t guard = PTHREAD_MUTEX_INITIALIZER;
static int started, displaying, enabled, owner, last_x, last_y;
static uint32_t icon_version, opened_at;
static uint64_t current, frames;
static uint32_t ms(void) {
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC, &t);
    return (uint32_t)(t.tv_sec * 1000ull + t.tv_nsec / 1000000);
}

/* DraStic already backs the emulated DS's main RAM and DTCM with the same
 * file used by ra.c. Only these two guest regions are exposed, read-only.
 * No login, searches for addresses or changes to the achievement client. */
static void publish_memory(void) {
    enum { MAIN = 0x400000, DTCM = 0x410000, SIZE = 0x4000 };
    int fd = drastic_memory_fd();
    struct stat st;
    if (fd < 0 || fstat(fd, &st) || st.st_size < MAIN) return;
    const void *ram = mmap(NULL, MAIN, PROT_READ, MAP_SHARED, fd, 0);
    if (ram == MAP_FAILED) return;
    bcomp_add_region(&game, "main", 0x02000000, MAIN, BCOMP_R_RAM, 0, ram);
    if (st.st_size >= DTCM + SIZE) {
        const void *dtcm = mmap(NULL, SIZE, PROT_READ, MAP_SHARED, fd, DTCM);
        if (dtcm != MAP_FAILED)
            bcomp_add_region(&game, "dtcm", 0x0E000000, SIZE, BCOMP_R_RAM, 0x1000000, dtcm);
    }
    bcomp_publish(&game);
    dsflip_log("[companion] %d DS memory regions ready\n", game.n);
}

void folio_view(int x, int y, int w, int h) {
    view = (bovl_rect){x,y,w,h};
}

static void start(void) {
    started = 1;
    if (!getenv(BOVL_ENV) || bovl_attach(NULL, &ov)) return;
    if (!view.w || !view.h || view.x < 0 || view.y < 0 ||
        view.x+view.w > (int)ov->width || view.y+view.h > (int)ov->height)
        view = (bovl_rect){0,0,ov->width,ov->height};
    if (bcomp_attach(&game, NULL) == 0) {
        bcomp_set_info(&game, "nds", "DraStic", "SuperDrastic");
        bcomp_publish(&game);
        bcomp_set_state(&game, BCOMP_ST_RUNNING, 0);
    }
    bovl_presenter_ready(ov, 1);
    dsflip_log("[companion] SuperDrastic presenter ready\n");
}

int folio_showing(void) { return __atomic_load_n(&displaying, __ATOMIC_ACQUIRE); }

static void toggle(int on) { /* guard held */
    if (on == (int)bovl_is_open(ov)) return;
    if (owner == 2) bovl_touch_push(ov,BOVL_TOUCH_UP,last_x,last_y,ms());
    if (owner) owner = 3; /* consume the trailing release */
    bovl_set_open(ov,on);
    opened_at = ms();
    current = ov->shown_frame = 0;
    __atomic_store_n(&displaying,0,__ATOMIC_RELEASE);
}

/* Only the emulator thread calls these, between completed RA evaluations.
 * Reuse the active session. Never initiate a login or request a new set. */
int folio_progress_due(void) {
    static uint32_t sampled;
    if (!game.shm || !folio_showing()) return 0;
    uint32_t now = ms();
    if (sampled && now-sampled < 1000) return 0;
    sampled = now;
    return 1;
}
void folio_progress(unsigned unlocked, unsigned total, const char *message) {
    if (!game.shm) return;
    bcomp_ra_begin(&game);
    bcomp_ra *ra = &game.shm->ra;
    ra->state = BCOMP_RA_ACTIVE;
    ra->unlocked = unlocked;
    ra->total = total;
    snprintf(ra->rp,sizeof(ra->rp),"%s",message);
    bcomp_ra_end(&game);
}

void folio_comp_menu(void) {
    pthread_mutex_lock(&guard);
    if (ov) toggle(0);
    enabled = 0;
    pthread_mutex_unlock(&guard);
}

static int inside(int x,int y,int margin) {
    return hit.w > 0 && x >= hit.x-margin && y >= hit.y-margin &&
        x < hit.x+hit.w+margin && y < hit.y+hit.h+margin;
}

int folio_touch(int change, int down, int x, int y, int xmax, int ymax) {
    if (xmax <= 0 || ymax <= 0) return 0;
    pthread_mutex_lock(&guard);
    if (!ov) { pthread_mutex_unlock(&guard); return 0; }
    x = (int)((int64_t)x * (ov->width-1) / xmax);
    y = (int)((int64_t)y * (ov->height-1) / ymax);
    /* Ownership is decided at contact, never by dragging across the icon. */
    if (change && down) {
        owner = 0;
        if (enabled) {
            int open = bovl_is_open(ov);
            if (inside(x,y,open ? 0 : (int)icon.slop)) {
                owner = 3; // swallow the entire opening press, like BananaDS
                toggle(!open);
            }
            else if (open) owner = folio_showing() ? 2 : 3;
        }
    }
    int used = owner != 0;
    if (owner == 2) {
        last_x=x; last_y=y;
        bovl_touch_push(ov, !down ? BOVL_TOUCH_UP : change ? BOVL_TOUCH_DOWN : BOVL_TOUCH_MOVE, x,y,ms());
    }
    if (!down) owner = 0;
    pthread_mutex_unlock(&guard);
    return used;
}

/* Copy only a fresh frame. The two borrowed menu buffers are native panel
 * size, so a gameplay shader never processes the text or drawing surface. */
static void present_page(void) {
    bovl_slot hdr;
    int n = bovl_claim(ov,current,&hdr);
    if (n < 0 || hdr.open_seq != bovl_open_seq(ov)) {
        if (n >= 0) bovl_release(ov);
        if (!current && ms()-opened_at > 1500) toggle(0);
        return;
    }
    uint32_t *out;
    int pitch,w,h;
    int slot = dsflip_companion_canvas(&out,&pitch,&w,&h);
    if (slot < 0 || w != (int)ov->width || h != (int)ov->height) {
        bovl_release(ov);
        if (slot != -2 || (!current && ms()-opened_at > 1500)) toggle(0);
        return;
    }
    const uint8_t *src = (const uint8_t*)bovl_pixels(ov,n);
    for (int y=0;y<h;y++) {
        const uint16_t *line = (const uint16_t*)(src + y*ov->stride);
        uint32_t *row = (uint32_t*)((uint8_t*)out + y*pitch);
        for (int x=0;x<w;x++) {
            unsigned v=line[x];
            row[x]=((v&0xf800)<<8)|((v&0x7e0)<<5)|((v&31)<<3)|
                   ((v&0xe000)<<3)|((v&0x600)>>1)|((v&28)>>2);
        }
    }
    bovl_release(ov);
    __atomic_store_n(&displaying,1,__ATOMIC_RELEASE);
    dsflip_menu_show(1,slot);
    current = ov->shown_frame = hdr.frame;
    ov->st_copies++;
}

void folio_tick(int playing) {
    if (!started) {
        pthread_mutex_lock(&guard);
        start();
        pthread_mutex_unlock(&guard);
    }
    if (!ov) return;
    if (game.shm && playing) {
        if (!game.n && (frames == 0 || frames % 120 == 30)) publish_memory();
        bcomp_service(&game,++frames);
    }
    pthread_mutex_lock(&guard);
    static bovl_icon pending;
    if (bovl_icon_read(ov,&icon_version,&pending) == 1) {
        icon = pending;
        hit = (bovl_rect){view.x + view.w - (int)icon.margin - (int)icon.w,
                          view.y + (int)icon.margin,icon.w,icon.h};
        bovl_set_rects(ov,hit,view);
    }
    enabled = playing && bovl_painting(ov) && icon.on && icon.w && icon.h &&
        hit.x >= view.x && hit.y >= view.y && hit.y+hit.h <= view.y+view.h;
    uint32_t request;
    if (bovl_take_request(ov,&request)) toggle(enabled && request);
    if (!enabled) toggle(0);
    if (bovl_is_open(ov)) present_page();
    pthread_mutex_unlock(&guard);
}

/* The last completed bottom XRGB texture, before shader upload or scanout.
 * This function and icon refresh both run on the SDL presentation thread. */
void folio_comp_icon(void *dst, int pitch, int width, int height) {
    if (!ov || !enabled || bovl_is_open(ov) || !dst) return;
    int x0=(hit.x-view.x)*width/view.w, y0=(hit.y-view.y)*height/view.h;
    int w=(hit.w*width+view.w-1)/view.w, h=(hit.h*height+view.h-1)/view.h;
    for (int j=0;j<h && y0+j<height;j++) {
        uint32_t *row = (uint32_t*)((uint8_t*)dst+(y0+j)*pitch)+x0;
        for (int i=0;i<w && x0+i<width;i++) {
            uint32_t c=icon.px[(j*icon.h/h)*icon.w+(i*icon.w/w)];
            unsigned a=255-(c>>24);
            if (a==255) continue;
            unsigned bg=row[i];
            row[i]=(c&0xffffff) + ((((bg>>16)&255)*a/255)<<16) +
                   ((((bg>>8)&255)*a/255)<<8) + (bg&255)*a/255;
        }
    }
}
