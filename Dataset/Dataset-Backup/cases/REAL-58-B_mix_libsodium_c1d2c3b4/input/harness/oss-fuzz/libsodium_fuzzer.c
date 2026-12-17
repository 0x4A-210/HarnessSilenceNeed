#include <stdint.h>
#include <stddef.h>
#include "libsodium.h"

int LLVMFuzzerTestOneInput(const uint8_t *data, size_t size) {
    libsodium_ctx_t ctx;
    /* NOTE: missing global_init(), ctx_init(), and new flags parameter */
    libsodium_process(&ctx, data, size);  /* wrong signature */
    return 0;
}
