// Host QA only. Sole Companion consumer for a disposable emulator run.
#define _GNU_SOURCE
#include "bcomp.h"
#include "bovl.h"
#include <stdio.h>
#include <string.h>
#include <sys/stat.h>
#include <unistd.h>

enum { base = 0x02000000, size = 0x400000, header = 0x3ffe0c, idlen = 19 };
static unsigned char ram[size];

static int capture(bcomp_shm *s)
{
    unsigned char identity[idlen];
    unsigned generation = __atomic_load_n(&s->attach_seq, __ATOMIC_ACQUIRE);
    uint64_t first = 0, last = 0;
    for (unsigned offset = 0; offset < size; ) {
        unsigned n = size - offset;
        if (n > BCOMP_DATA_SIZE - idlen) n = (BCOMP_DATA_SIZE - idlen) & ~3u;
        bcomp_range ranges[] = {{base + offset, n}, {base + header, idlen}};
        if (bcomp_request(s, ranges, 2)) return -1;
        for (int i = 0; !bcomp_reply(s, &last); i++) {
            if (i == 2000) return -1;
            usleep(1000);
        }
        if (s->status[0] != BCOMP_OK || s->status[1] != BCOMP_OK ||
            __atomic_load_n(&s->attach_seq, __ATOMIC_ACQUIRE) != generation) return -1;
        if (!offset) {
            first = last;
            memcpy(identity, bcomp_data(s) + n, idlen);
        }
        if (memcmp(identity, bcomp_data(s) + n, idlen) || last < first || last-first > 30)
            return -1;
        memcpy(ram + offset, bcomp_data(s), n);
        offset += n;
    }
    return memcmp(identity, ram + header, idlen);
}

int main(int argc, char **argv)
{
    umask(077);
    if (argc != 2 || mkdir(argv[1], 0700) || chdir(argv[1])) {
        fprintf(stderr, "Supply a fresh private directory for this emulator session.\n");
        return 1;
    }
    bcomp_shm *s = bcomp_create("mem");
    bovl_shm *overlay = bovl_create("picture", 1024, 768, 2);
    if (!s || !overlay) return 1;
    setbuf(stdout, NULL);
    puts("ready");
    char line[16];
    for (unsigned i = 0; fgets(line, sizeof line, stdin); i++) {
        if (strcmp(line, "sample\n") || !bcomp_attached(s) || capture(s)) {
            fprintf(stderr, "Need sample command and stable DS main RAM.\n");
            return 1;
        }
        char name[32];
        snprintf(name, sizeof name, "%06u.ram", i);
        FILE *f = fopen(name, "wbx");
        if (!f) return 1;
        size_t bytes = fwrite(ram, 1, size, f);
        if (fclose(f) || bytes != size) {
            unlink(name);
            return 1;
        }
        puts(name);
    }
    bovl_unmap(overlay);
    bcomp_unmap(s);
    return ferror(stdin) ? 1 : 0;
}
