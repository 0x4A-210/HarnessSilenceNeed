#ifndef LZ4_H
#define LZ4_H
#include <stddef.h>
/* Build-time feature flag: ENABLE_LZ4_SAFE_DEFAULTS */
#ifndef ENABLE_LZ4_SAFE_DEFAULTS
#define ENABLE_LZ4_SAFE_DEFAULTS 1
#endif
int lz4_run(const void *buf, size_t len, int mode);
#endif
