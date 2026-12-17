#ifndef REDIS_H
#define REDIS_H
#include <stddef.h>
/* Post-change: combined lifecycle + api changes */
int redis_global_init(void);
int redis_process(const void *buf, size_t len, int flags); /* flags added */
void redis_global_cleanup(void);
#endif
