#include <stdint.h>
#include <stddef.h>
#include "libyaml.h"

int LLVMFuzzerTestOneInput(const uint8_t *data, size_t size) {
    /* NOTE: built without LIBYAML_SAFE_DEFAULTS — misses safety checks */
    libyaml_process(data, size);
    return 0;
}
