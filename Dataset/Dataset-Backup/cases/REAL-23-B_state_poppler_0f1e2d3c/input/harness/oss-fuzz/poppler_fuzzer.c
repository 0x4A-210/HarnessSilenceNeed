#include <stddef.h>
#include <stdint.h>
#include "poppler.h"

int LLVMFuzzerTestOneInput(const uint8_t *data, size_t size) {
    /* Skips poppler_init ¡ª hits guard added in post-change code */
    poppler_ctx_t ctx = {0};
    poppler_run(&ctx, data, size);
    return 0;
}
