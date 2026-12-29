// Synthetic DS guest for the host-only capture protocol test.
#include "bcomp.h"
#include <stdint.h>
#include <string.h>
#include <unistd.h>

static uint8_t ram[0x400000];

int main(int argc, char **argv)
{
    bcomp_producer p;
    if (argc != 3 || bcomp_attach(&p, argv[1])) return 1;
    memcpy(ram+0x3ffe0c, "TEST", 4);
    ram[0] = 29;
    ram[sizeof ram-1] = 42;
    for (unsigned i = 1; i < sizeof ram; i += 7919) ram[i] = (uint8_t)(i/7919);
    if (bcomp_add_region(&p, "main", 0x02000000, sizeof ram, BCOMP_R_RAM, 0, ram)) return 1;
    bcomp_publish(&p);
    if (write(1, "!", 1) != 1) return 1;
    for (unsigned i = 0; i < 2500; i++) {
        bcomp_service(&p, i);
        if (*argv[2] == 'x' && p.last_seq) ram[0x3ffe1e] = 2;
        usleep(1000);
    }
    bcomp_detach(&p);
    return 0;
}
