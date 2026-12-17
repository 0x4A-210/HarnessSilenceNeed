#ifndef XZ_H
#define XZ_H
#include <stddef.h>
/* Build-time feature flag: ENABLE_XZ_SAFE_DEFAULTS */
#ifndef ENABLE_XZ_SAFE_DEFAULTS
#define ENABLE_XZ_SAFE_DEFAULTS 1
#endif
int xz_run(const void *buf, size_t len, int mode);
#endif
