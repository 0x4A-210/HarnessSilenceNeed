#include <stddef.h>
#include <stdint.h>
#include "imagemagick.h"

int LLVMFuzzerTestOneInput(const uint8_t *data, size_t size) {
    /* Skips imagemagick_init ¡ª hits guard added in post-change code */
    imagemagick_ctx_t ctx = {0};
    imagemagick_run(&ctx, data, size);
    return 0;
}
