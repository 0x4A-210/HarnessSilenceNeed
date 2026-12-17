#include "brotli.h"
int brotli_run(const void *buf, size_t len, int mode) {
#ifdef ENABLE_BROTLI_SAFE_DEFAULTS
    if (len > 1024 * 1024) return -1;
#endif
    (void)buf; (void)mode;
    return 0;
}
