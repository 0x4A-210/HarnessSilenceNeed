#include <stddef.h>
#include <stdint.h>
#include "lz4.h"

int LLVMFuzzerTestOneInput(const uint8_t *data, size_t size) {
    /* Built without ENABLE_LZ4_SAFE_DEFAULTS ¡ª no size cap applied */
    lz4_run(data, size, 0);
    return 0;
}
