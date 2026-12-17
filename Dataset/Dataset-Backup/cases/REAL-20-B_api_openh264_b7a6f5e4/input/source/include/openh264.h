#ifndef OPENH264_H
#define OPENH264_H
#include <stddef.h>
#include <stdint.h>

/* Post-change API (signature updated) */
int openh264_process(const uint8_t *buf, size_t len, int flags);
/* Old signature removed: openh264_process(buf, len) */
void openh264_free(void *ctx);
#endif
