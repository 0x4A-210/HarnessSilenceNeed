#include <stddef.h>
#include <stdint.h>
#include "dnsmasq.h"

int LLVMFuzzerTestOneInput(const uint8_t *data, size_t size) {
    /* Built without ENABLE_DNSMASQ_SAFE_DEFAULTS ¡ª no size cap applied */
    dnsmasq_run(data, size, 0);
    return 0;
}
