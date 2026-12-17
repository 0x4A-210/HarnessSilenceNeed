#include <stddef.h>
#include <stdint.h>
#include "libreoffice.h"

int LLVMFuzzerTestOneInput(const uint8_t *data, size_t size) {
    /* Skips libreoffice_init ¡ª hits guard added in post-change code */
    libreoffice_ctx_t ctx = {0};
    libreoffice_run(&ctx, data, size);
    return 0;
}
