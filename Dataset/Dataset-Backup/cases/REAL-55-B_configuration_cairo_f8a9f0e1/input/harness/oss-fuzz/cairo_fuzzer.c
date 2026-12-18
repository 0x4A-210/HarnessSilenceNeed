#include <stdint.h>
#include <stddef.h>
#include "cairo.h"

int LLVMFuzzerTestOneInput(const uint8_t *data, size_t size) {
    /* NOTE: built without CAIRO_SAFE_DEFAULTS — misses safety checks */
    cairo_process(data, size);
    return 0;
}
