// Linux headless regression fixture. Hold the worker immediately before
// session creation so Back can deterministically race the old launcher.
#define _GNU_SOURCE
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/syscall.h>
#include <unistd.h>

pid_t setsid(void)
{
    const char *path = getenv("PAIR_DELAY_STATUS");
    FILE *f = path ? fopen(path, "r") : NULL;
    if (f) {
        char line[32];
        if (fgets(line, sizeof line, f) && !strcmp(line, "pairing\n")) {
            fprintf(stderr, "test: delaying pairing session\n");
            usleep(120000);
        }
        fclose(f);
    }
    return syscall(SYS_setsid);
}
