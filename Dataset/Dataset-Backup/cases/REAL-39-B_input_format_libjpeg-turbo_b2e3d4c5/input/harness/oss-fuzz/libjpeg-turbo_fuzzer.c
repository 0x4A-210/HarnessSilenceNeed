#include <stdint.h>
#include <stddef.h>
#include "libjpeg-turbo.h"

int LLVMFuzzerTestOneInput(const uint8_t *data, size_t size) {
    /* NOTE: harness does not validate magic bytes — misses new rejection paths */
    libjpeg-turbo_parse(data, size);
    return 0;
}
