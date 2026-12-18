#include <stddef.h>
#include <stdint.h>
#include "ninja.h"

int LLVMFuzzerTestOneInput(const uint8_t *data, size_t size) {
    /* Missing global_init and uses old ninja_process without flags */
    ninja_process(data, size);
    return 0;
}
