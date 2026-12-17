#ifndef BROTLI_H
#define BROTLI_H
#include <stddef.h>
/* Build-time feature flag: ENABLE_BROTLI_SAFE_DEFAULTS */
#ifndef ENABLE_BROTLI_SAFE_DEFAULTS
#define ENABLE_BROTLI_SAFE_DEFAULTS 1
#endif
int brotli_run(const void *buf, size_t len, int mode);
#endif
