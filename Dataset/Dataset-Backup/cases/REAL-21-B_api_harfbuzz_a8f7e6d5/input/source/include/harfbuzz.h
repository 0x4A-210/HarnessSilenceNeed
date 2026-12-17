#ifndef HARFBUZZ_H
#define HARFBUZZ_H
#include <stddef.h>
#include <stdint.h>

/* Post-change API (signature updated) */
int harfbuzz_process(const uint8_t *buf, size_t len, int flags);
/* Old signature removed: harfbuzz_process(buf, len) */
void harfbuzz_free(void *ctx);
#endif
