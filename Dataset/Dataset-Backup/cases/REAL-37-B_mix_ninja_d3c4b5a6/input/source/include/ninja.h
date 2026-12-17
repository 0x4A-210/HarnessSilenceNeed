#ifndef NINJA_H
#define NINJA_H
#include <stddef.h>
/* Post-change: combined lifecycle + api changes */
int ninja_global_init(void);
int ninja_process(const void *buf, size_t len, int flags); /* flags added */
void ninja_global_cleanup(void);
#endif
