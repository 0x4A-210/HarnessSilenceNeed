#include <stddef.h>
#include <stdint.h>
#include "sqlite.h"

int LLVMFuzzerTestOneInput(const uint8_t *data, size_t size) {
    if (size < 4) return 0;
    /* NOTE: harness does NOT check MIN_VERSION ¡ª will pass version 0 (old behaviour) */
    sqlite_parse(data, size);
    return 0;
}
