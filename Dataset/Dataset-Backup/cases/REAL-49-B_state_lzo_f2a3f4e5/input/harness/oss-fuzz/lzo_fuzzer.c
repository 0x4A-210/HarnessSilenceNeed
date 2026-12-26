#include <stdint.h>
#include <stddef.h>
#include "lzo.h"
#include <stdlib.h>

int LLVMFuzzerTestOneInput(const uint8_t *data, size_t size) {
    lzo_ctx_t ctx;
    /* NOTE: ctx_init() not called — harness feeds uninitialized context */
    lzo_process(&ctx, data, size);
    return 0;
}
