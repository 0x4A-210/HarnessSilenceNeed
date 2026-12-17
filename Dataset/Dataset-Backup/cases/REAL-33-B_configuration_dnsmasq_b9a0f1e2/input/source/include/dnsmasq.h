#ifndef DNSMASQ_H
#define DNSMASQ_H
#include <stddef.h>
/* Build-time feature flag: ENABLE_DNSMASQ_SAFE_DEFAULTS */
#ifndef ENABLE_DNSMASQ_SAFE_DEFAULTS
#define ENABLE_DNSMASQ_SAFE_DEFAULTS 1
#endif
int dnsmasq_run(const void *buf, size_t len, int mode);
#endif
