#include <stdint.h>
#include <stddef.h>
#include "json-c.h"

int LLVMFuzzerTestOneInput(const uint8_t *data, size_t size) {
    /* NOTE: old two-argument call; new API requires flags parameter */
    json-c_process(data, size);  /* compile error after change */
    return 0;
}
