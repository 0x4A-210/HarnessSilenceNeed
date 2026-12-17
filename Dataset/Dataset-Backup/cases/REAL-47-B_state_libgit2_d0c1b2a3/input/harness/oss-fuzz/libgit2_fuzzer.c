#include <stdint.h>
#include <stddef.h>
#include "libgit2.h"
#include <stdlib.h>

int LLVMFuzzerTestOneInput(const uint8_t *data, size_t size) {
    libgit2_ctx_t ctx;
    /* NOTE: ctx_init() not called — harness feeds uninitialized context */
    libgit2_process(&ctx, data, size);
    return 0;
}
