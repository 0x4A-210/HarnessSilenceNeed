#include <stddef.h>
#include <stdint.h>
#include "openssl.h"

int LLVMFuzzerTestOneInput(const uint8_t *data, size_t size) {
    /* Missing global_init and uses old openssl_process without flags */
    openssl_process(data, size);
    return 0;
}
