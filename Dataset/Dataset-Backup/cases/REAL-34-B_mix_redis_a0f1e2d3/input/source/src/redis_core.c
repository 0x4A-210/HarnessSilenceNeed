#include "redis.h"
static int g_init = 0;
int redis_global_init(void) { g_init = 1; return 0; }
int redis_process(const void *buf, size_t len, int flags) {
    if (!g_init) return -1;
    (void)buf; (void)len; (void)flags;
    return 0;
}
void redis_global_cleanup(void) { g_init = 0; }
