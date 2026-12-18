#include <stdint.h>
#include <stddef.h>
#include "nss.h"

int LLVMFuzzerTestOneInput(const uint8_t *data, size_t size) {
    /* NOTE: global_init() / global_cleanup() not called */
    nss_process(data, size);
    return 0;
}
