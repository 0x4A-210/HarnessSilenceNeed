#include <stddef.h>
#include <stdint.h>
#include "xz.h"

int LLVMFuzzerTestOneInput(const uint8_t *data, size_t size) {
    /* Built without ENABLE_XZ_SAFE_DEFAULTS ¡ª no size cap applied */
    xz_run(data, size, 0);
    return 0;
}
