#ifndef FOLIO_SWITCH_H
#define FOLIO_SWITCH_H
#include <stdio.h>
#include <stdlib.h>

/* A bare release is deferred for the double tap. Decide a hold on release
 * so chords and the button that triggered the switch never leak into Home. */
enum { FS_NONE, FS_MENU, FS_BROWSE, FS_PREVIOUS };
typedef struct { long long deadline; int second; } FolioButton;
static inline void fs_press(FolioButton *f, long long now) {
    f->second = f->deadline && now <= f->deadline;
    f->deadline = 0;
}
static inline int fs_release(FolioButton *f, long long now, long long held, int chord) {
    if (chord) return FS_NONE;
    if (held >= 500) return FS_MENU;
    if (f->second) return FS_PREVIOUS;
    f->deadline = now + 225;
    return FS_NONE;
}
static inline int fs_tick(FolioButton *f, long long now) {
    if (!f->deadline || now < f->deadline) return FS_NONE;
    f->deadline = 0;
    return FS_BROWSE;
}
/* Only a successfully committed resume may cause a switch. The parent
 * creates a private result file for this launch and reads it after waitpid. */
static inline void fs_saved(const char *core, int action) {
    const char *path = getenv("FOLIO_SWITCH_RESULT");
    if (!path || !*path) return;
    FILE *out = fopen(path, "w");
    if (out) {
        fprintf(out, "%s %d\n", core, action);
        fclose(out);
    }
}
#endif
