#ifndef HTTPD_H
#define HTTPD_H
#include <stddef.h>
/* Lifecycle: library now requires global_init / global_cleanup */
int httpd_global_init(void);
void httpd_global_cleanup(void);
int httpd_run(const void *buf, size_t len);
#endif
