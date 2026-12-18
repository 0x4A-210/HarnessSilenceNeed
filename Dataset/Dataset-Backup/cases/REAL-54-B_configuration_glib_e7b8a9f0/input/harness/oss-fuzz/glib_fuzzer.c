#include <stdint.h>
#include <stddef.h>
#include "glib.h"

int LLVMFuzzerTestOneInput(const uint8_t *data, size_t size) {
    /* NOTE: built without GLIB_SAFE_DEFAULTS — misses safety checks */
    glib_process(data, size);
    return 0;
}
