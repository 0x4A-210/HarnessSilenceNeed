#ifndef NGHTTP2_H
#define NGHTTP2_H
#include <stddef.h>
/* Lifecycle: library now requires global_init / global_cleanup */
int nghttp2_global_init(void);
void nghttp2_global_cleanup(void);
int nghttp2_run(const void *buf, size_t len);
#endif
