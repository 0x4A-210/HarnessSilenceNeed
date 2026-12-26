#include <stddef.h>
#include <stdint.h>
#include "brotli.h"

int LLVMFuzzerTestOneInput(const uint8_t *data, size_t size) {
    /* Built without ENABLE_BROTLI_SAFE_DEFAULTS ¡ª no size cap applied */
    brotli_run(data, size, 0);
    return 0;
}
