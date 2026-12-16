#include <stdio.h>

int main(int argc, char **argv)
{
    return puts(argc > 0 ? argv[0] : "manylinux RELRO probe") < 0;
}
