#include <stdint.h>
#include <stddef.h>
#include "icu.h"

int LLVMFuzzerTestOneInput(const uint8_t *data, size_t size) {
    icu_ctx_t ctx;
    /* NOTE: missing global_init(), ctx_init(), and new flags parameter */
    icu_process(&ctx, data, size);  /* wrong signature */
    return 0;
}
