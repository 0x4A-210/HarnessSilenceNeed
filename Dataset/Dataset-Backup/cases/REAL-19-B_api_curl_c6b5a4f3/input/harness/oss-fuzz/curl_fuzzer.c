#include <stddef.h>
#include <stdint.h>
#include "curl.h"

int LLVMFuzzerTestOneInput(const uint8_t *data, size_t size) {
    /* Old call: missing new 'flags' parameter ¡ª compile error post-change */
    curl_process(data, size);
    return 0;
}
