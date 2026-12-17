#include "harfbuzz.h"
#include <stdlib.h>
int harfbuzz_process(const uint8_t *buf, size_t len, int flags) {
    if (!buf || len == 0) return -1;
    /* flags: 0x01=strict, 0x02=verbose (new parameter) */
    (void)flags;
    return 0;
}
void harfbuzz_free(void *ctx) { free(ctx); }
