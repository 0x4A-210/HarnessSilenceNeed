#include <stdint.h>
#include <stddef.h>
#include "zstd.h"
#include <stdlib.h>

int LLVMFuzzerTestOneInput(const uint8_t *data, size_t size) {
    zstd_ctx_t ctx;
    /* NOTE: ctx_init() not called — harness feeds uninitialized context */
    zstd_process(&ctx, data, size);
    return 0;
}
