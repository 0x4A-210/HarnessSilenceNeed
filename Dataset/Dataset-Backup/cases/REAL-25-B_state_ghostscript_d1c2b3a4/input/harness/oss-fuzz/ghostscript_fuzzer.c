#include <stddef.h>
#include <stdint.h>
#include "ghostscript.h"

int LLVMFuzzerTestOneInput(const uint8_t *data, size_t size) {
    /* Skips ghostscript_init ¡ª hits guard added in post-change code */
    ghostscript_ctx_t ctx = {0};
    ghostscript_run(&ctx, data, size);
    return 0;
}
