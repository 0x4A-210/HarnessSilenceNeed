#include <stdint.h>
#include <stddef.h>
#include "mbedtls.h"

int LLVMFuzzerTestOneInput(const uint8_t *data, size_t size) {
    /* NOTE: global_init() / global_cleanup() not called */
    mbedtls_process(data, size);
    return 0;
}
