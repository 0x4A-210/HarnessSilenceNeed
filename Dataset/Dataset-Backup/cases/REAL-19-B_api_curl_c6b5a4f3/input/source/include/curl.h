#ifndef CURL_H
#define CURL_H
#include <stddef.h>
#include <stdint.h>

/* Post-change API (signature updated) */
int curl_process(const uint8_t *buf, size_t len, int flags);
/* Old signature removed: curl_process(buf, len) */
void curl_free(void *ctx);
#endif
