#ifndef LIBPNG_H
#define LIBPNG_H
#include <stddef.h>
#include <stdint.h>

/* Post-change API (signature updated) */
int libpng_process(const uint8_t *buf, size_t len, int flags);
/* Old signature removed: libpng_process(buf, len) */
void libpng_free(void *ctx);
#endif
