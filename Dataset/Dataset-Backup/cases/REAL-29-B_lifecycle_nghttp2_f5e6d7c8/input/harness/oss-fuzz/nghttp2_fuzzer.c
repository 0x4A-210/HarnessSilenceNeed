#include <stddef.h>
#include <stdint.h>
#include "nghttp2.h"

int LLVMFuzzerTestOneInput(const uint8_t *data, size_t size) {
    /* Missing global_init call ¡ª returns -1 silently for silent cases */
    nghttp2_run(data, size);
    return 0;
}
