// Host test. Only the physical display and emulator-owned backing file are simulated.
#include "folio_companion.h"
#include "bovl.h"
#include "bcomp.h"
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>
#include <string.h>

static int fd, width, height, busy, flips;
static uint32_t screen[1024*768], page[1024*768];
int drastic_memory_fd(void) { return fd; }
void dsflip_log(const char *fmt, ...) { (void)fmt; }
int dsflip_companion_canvas(uint32_t **p,int *pitch,int *w,int *h) {
    *p=screen; *pitch=4*width; *w=width; *h=height;
    return busy ? -2 : 0;
}
void dsflip_menu_show(int panel,int n) { assert(panel==1 && n==0); flips++; }
static int touch(int change,int down,int x,int y) {
    return folio_touch(change,down,x,y,width-1,height-1);
}
int main(int argc,char **argv) {
    assert(argc==2);
    width=atoi(argv[1]); assert(width==1024 || width==640);
    height=width*3/4;
    int left=width==640?64:0, top=left*3/4;
    char dir[]="/tmp/folio-test-XXXXXX";
    assert(mkdtemp(dir) && !chdir(dir));
    FILE *ram=tmpfile(); assert(ram); fd=fileno(ram);
    assert(!ftruncate(fd,0x414000));
    bcomp_shm *link=bcomp_create("data");
    bovl_shm *o=bovl_create("screen",width,height,3);
    assert(link && o);
    setenv(BCOMP_ENV,"data",1); setenv(BOVL_ENV,"screen",1);
    bovl_painter_start(o);
    uint32_t icon[400]; for (int i=0;i<400;i++) icon[i]=0xffff0000;
    bovl_set_icon(o,icon,20,20,1,0,BOVL_CORNER_TR,2,4);
    folio_view(left,top,width-2*left,height-2*top);
    folio_tick(1);
    assert(bcomp_attached(link) && link->region_count==2 && !strcmp(link->frontend,"SuperDrastic"));
    bcomp_range req[]={{0x2020000,1},{0xe000000,1},{0x2400000,1}};
    for (unsigned char value=7;value<=8;value++) {
        assert(pwrite(fd,&value,1,0x20000)==1 && pwrite(fd,&value,1,0x410000)==1);
        assert(!bcomp_request(link,req,3)); folio_tick(1);
        assert(bcomp_reply(link,NULL) && bcomp_data(link)[0]==value && bcomp_data(link)[1]==value);
        assert(link->status[2]==BCOMP_UNMAPPED);
    }
    folio_comp_icon(screen,width*4,width,height);
    assert(screen[10*width+width-10]==0xff0000);
    int x=width-left-10,y=top+10;
    assert(!touch(1,1,110,110) && !touch(0,1,x,y) && !touch(1,0,x,y));
    assert(!bovl_is_open(o) && !folio_progress_due());
    assert(touch(1,1,x,y) && bovl_is_open(o));
    assert(touch(0,1,40,70) && touch(1,0,40,70) && !o->touch_head);
    assert(touch(1,1,x,y) && !bovl_is_open(o) && touch(1,0,x,y));
    assert(touch(1,1,x,y) && bovl_is_open(o) && touch(1,0,x,y));
    bovl_rect full={0,0,width,height};
    page[0]=0xff00ff; page[1]=0x00ff00;
    assert(bovl_paint_xrgb(o,page,width,full,bovl_open_seq(o)));
    busy=1; folio_tick(1); assert(!folio_showing() && !flips);
    busy=0; folio_tick(1); folio_tick(1);
    assert(folio_showing() && flips==1 && screen[0]==page[0] && screen[1]==page[1]);
    assert(folio_progress_due() && !folio_progress_due());
    folio_progress(7,25,"Lap 2 of 3");
    bcomp_ra progress;
    assert(!bcomp_ra_read(link,&progress) && progress.state==BCOMP_RA_ACTIVE);
    assert(progress.total==25 && progress.unlocked==7 && !strcmp(progress.rp,"Lap 2 of 3"));
    assert(touch(1,1,130,270) && touch(0,1,150,280));
    folio_comp_menu();
    assert(!folio_showing() && !bovl_is_open(o) && touch(1,0,150,280));
    uint32_t tail=0,lost=0; bovl_touch t;
    for (unsigned i=1;i<=3;i++) assert(bovl_touch_next(o,&tail,&t,&lost) && t.type==i);
    assert(!lost && t.x==150 && t.y==280);
    bovl_request_open(o,1); folio_tick(1);
    assert(!folio_showing() && flips==1); // reject the previous session's picture
    bovl_painter_stop(o); folio_tick(1);
    assert(!bovl_is_open(o) && !touch(1,1,x,y));
    bovl_unmap(o); bcomp_unmap(link); fclose(ram);
    assert(!unlink("data") && !unlink("screen") && !chdir("/") && !rmdir(dir));
    printf("PASS SuperDrastic %dx%d, counters, icon, touch, menu, stale frames and painter stop\n",width,height);
}
