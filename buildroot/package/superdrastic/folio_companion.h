#pragma once
#include <stdint.h>

/* The emulation thread owns painting and game data. The touch thread only
 * routes gestures. No worker may overwrite the panel while a page owns it. */
void folio_tick(int playing);
void folio_comp_icon(void *dst, int pitch, int width, int height);
void folio_comp_menu(void);
int folio_touch(int change, int down, int x, int y, int xmax, int ymax);
int folio_showing(void);
void folio_view(int x, int y, int w, int h);
int folio_progress_due(void);
void folio_progress(unsigned unlocked, unsigned total, const char *message);
