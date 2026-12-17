#include "httpd.h"
static int g_initialized = 0;
int httpd_global_init(void) { g_initialized = 1; return 0; }
void httpd_global_cleanup(void) { g_initialized = 0; }
int httpd_run(const void *buf, size_t len) {
    if (!g_initialized) return -1; /* new guard */
    (void)buf; (void)len;
    return 0;
}
