#ifndef PCRE2_H
#define PCRE2_H
#include <stddef.h>
/* Lifecycle: library now requires global_init / global_cleanup */
int pcre2_global_init(void);
void pcre2_global_cleanup(void);
int pcre2_run(const void *buf, size_t len);
#endif
