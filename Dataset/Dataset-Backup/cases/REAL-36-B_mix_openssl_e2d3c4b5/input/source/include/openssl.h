#ifndef OPENSSL_H
#define OPENSSL_H
#include <stddef.h>
/* Post-change: combined lifecycle + api changes */
int openssl_global_init(void);
int openssl_process(const void *buf, size_t len, int flags); /* flags added */
void openssl_global_cleanup(void);
#endif
