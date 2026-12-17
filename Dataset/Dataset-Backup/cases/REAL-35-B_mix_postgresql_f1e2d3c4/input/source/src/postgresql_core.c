#include "postgresql.h"
static int g_init = 0;
int postgresql_global_init(void) { g_init = 1; return 0; }
int postgresql_process(const void *buf, size_t len, int flags) {
    if (!g_init) return -1;
    (void)buf; (void)len; (void)flags;
    return 0;
}
void postgresql_global_cleanup(void) { g_init = 0; }
