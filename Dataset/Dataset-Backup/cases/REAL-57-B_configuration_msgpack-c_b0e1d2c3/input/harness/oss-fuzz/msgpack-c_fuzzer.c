#include <stdint.h>
#include <stddef.h>
#include "msgpack-c.h"

int LLVMFuzzerTestOneInput(const uint8_t *data, size_t size) {
    /* NOTE: built without MSGPACK-C_SAFE_DEFAULTS — misses safety checks */
    msgpack-c_process(data, size);
    return 0;
}
