#include <dlfcn.h>
#include <stdio.h>
#include <time.h>

int main(int argc, char **argv)
{
    if (argc < 2)
        return 2;
    for (int index = 1; index < argc; index++) {
        struct timespec start;
        struct timespec stop;
        if (clock_gettime(CLOCK_MONOTONIC_RAW, &start) ||
            !dlopen(argv[index], RTLD_LAZY | RTLD_LOCAL)) {
            fprintf(stderr, "%s: %s\n", argv[index], dlerror());
            return 1;
        }
        if (clock_gettime(CLOCK_MONOTONIC_RAW, &stop))
            return 1;
        long long elapsed = (stop.tv_sec - start.tv_sec) * 1000000000LL + stop.tv_nsec - start.tv_nsec;
        printf("%s\t%lld\n", argv[index], elapsed);
    }
    return 0;
}
