/* Bounded allocation experiment: compile with -O0 -g. */
#include <stdlib.h>
#include <string.h>
#include <stdio.h>
#include <unistd.h>
int main(int argc, char **argv) {
    int release = argc == 2 && strcmp(argv[1], "--fixed") == 0;
    for (int i=0;i<10;i++) {
        size_t n=4*1024*1024;
        unsigned char *p=malloc(n);
        if (!p) { perror("malloc"); return 1; }
        memset(p, 1, n);
        printf("iteration=%d pid=%ld\n",i+1,(long)getpid());
        fflush(stdout);
        if (release) free(p);
        usleep(100000);
    }
    return 0;
}
