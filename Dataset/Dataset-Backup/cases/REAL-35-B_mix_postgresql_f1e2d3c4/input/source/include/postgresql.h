#ifndef POSTGRESQL_H
#define POSTGRESQL_H
#include <stddef.h>
/* Post-change: combined lifecycle + api changes */
int postgresql_global_init(void);
int postgresql_process(const void *buf, size_t len, int flags); /* flags added */
void postgresql_global_cleanup(void);
#endif
