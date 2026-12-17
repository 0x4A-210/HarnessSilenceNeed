#ifndef PROTOBUF_H
#define PROTOBUF_H
#include <stddef.h>
/* Lifecycle: library now requires global_init / global_cleanup */
int protobuf_global_init(void);
void protobuf_global_cleanup(void);
int protobuf_run(const void *buf, size_t len);
#endif
