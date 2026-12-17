#include <stddef.h>
#include <stdint.h>
#include "redis.h"

int LLVMFuzzerTestOneInput(const uint8_t *data, size_t size) {
    /* Missing global_init and uses old redis_process without flags */
    redis_process(data, size);
    return 0;
}
