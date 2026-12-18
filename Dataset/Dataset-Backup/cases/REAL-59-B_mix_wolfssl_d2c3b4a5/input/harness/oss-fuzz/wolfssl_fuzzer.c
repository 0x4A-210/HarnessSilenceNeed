#include <stdint.h>
#include <stddef.h>
#include "wolfssl.h"

int LLVMFuzzerTestOneInput(const uint8_t *data, size_t size) {
    wolfssl_ctx_t ctx;
    /* NOTE: missing global_init(), ctx_init(), and new flags parameter */
    wolfssl_process(&ctx, data, size);  /* wrong signature */
    return 0;
}
