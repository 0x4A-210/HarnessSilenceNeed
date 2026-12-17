#include "openh264.h"
#include <stdlib.h>
int openh264_process(const uint8_t *buf, size_t len, int flags) {
    if (!buf || len == 0) return -1;
    /* flags: 0x01=strict, 0x02=verbose (new parameter) */
    (void)flags;
    return 0;
}
void openh264_free(void *ctx) { free(ctx); }
