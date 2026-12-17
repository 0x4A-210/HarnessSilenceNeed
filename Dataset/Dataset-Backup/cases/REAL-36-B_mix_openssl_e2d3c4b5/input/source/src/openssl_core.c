#include "openssl.h"
static int g_init = 0;
int openssl_global_init(void) { g_init = 1; return 0; }
int openssl_process(const void *buf, size_t len, int flags) {
    if (!g_init) return -1;
    (void)buf; (void)len; (void)flags;
    return 0;
}
void openssl_global_cleanup(void) { g_init = 0; }
