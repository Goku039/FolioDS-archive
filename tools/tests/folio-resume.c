// Link the actual interposers into the test so RTLD_NEXT resolves libc.
#include "resume.c"
#include <assert.h>
static int muted, undo;
volatile int dsflip_hold;
void menu_undo_ready(int ready) { undo = ready; }
void audio_mute(int on) { muted = on; }
void audio_hand_off(void) { abort(); }
void dsflip_log(const char *fmt, ...) {}
void cpugov_boost(int ms) {}
void dsflip_toast(const char *a, const char *b, uint32_t c, int ms) {}
const char *menu_game_title(void) { return "test"; }

int main(void) {
    const char *slot = "test_1.dss";
    unsigned char hdr[0x44] = "DraStic-SaveState", raw[196608] = {0}, buf[4096];
    unsigned long len = sizeof buf;
    assert(compress(buf, &len, raw, sizeof raw) == Z_OK);
    btn_load = 1; btn_save = 2; btn_press = btn_release = -1;
    assert(resume_menu_load(slot, "undo", "", "") == -2);
    FILE *f = fopen(slot, "wb");
    assert(f && fwrite(hdr, 1, sizeof hdr, f) == sizeof hdr);
    assert(!fflush(f) && !state_readable(slot));
    assert(fwrite(buf, 1, len - 1, f) == len - 1);
    assert(!fflush(f) && !state_readable(slot));
    assert(fputc(buf[len-1] ^ 1, f) >= 0);
    assert(!fflush(f) && !state_readable(slot));
    assert(!fseek(f, -1, SEEK_END) && fputc(buf[len-1], f) >= 0 && !fclose(f));
    assert(state_readable(slot));
    strcpy(resume_path, "resume.dss");
    assert(!link(slot, resume_path));
    want_load = 1;
    assert(resume_menu_busy() && resume_menu_save("save", "", "") < 0);
    resume_frame();
    assert(loading && resume_menu_busy() && !access(slot, R_OK));
    assert(!load_redirects);
    assert(!rename(resume_path, "moved") && !fopen(slot, "rb"));
    assert(open(slot, O_RDONLY) == -1 && !load_redirects);
    assert(!rename("moved", resume_path));
    frames += 151;
    resume_frame();
    assert(!resume_menu_busy() && !access(resume_path, R_OK));
    want_load = 1;
    resume_frame();
    int fd = open(slot, O_RDONLY);
    assert(fd >= 0 && load_redirects && !close(fd));
    frames += 151;
    resume_frame();
    assert(access(resume_path, F_OK) && !access(slot, R_OK));

    for (int status = -1; status <= 1; status++) {
        dsflip_hold = muted = 1;
        assert(!resume_menu_load(slot, "undo", "Loaded", ""));
        assert(m_saving && resume_menu_busy());
        m_saved = status;
        if (!status) frames += 301; // undo timeout
        resume_frame();
        if (status == 1) {
            assert(undo && m_loading && !access(slot, R_OK) && !m_redirs);
            f = fopen(slot, "rb");
            assert(f && m_redirs && !fclose(f));
            resume_frame();
            frames += 20;
            resume_frame();
        } else assert(!undo && !m_loading);
        assert(!resume_menu_busy() && !muted && !dsflip_hold);
    }
    // A directory can open for reading on Linux but fread fails.
    assert(move_file(".", slot) == -1 && state_readable(slot));
    assert(!move_file(slot, "copy") && state_readable("copy") && access(slot, F_OK));
    puts("State handling passed");
}
