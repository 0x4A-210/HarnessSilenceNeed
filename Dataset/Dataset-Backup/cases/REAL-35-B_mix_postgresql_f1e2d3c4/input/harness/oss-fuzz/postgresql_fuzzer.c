#include <stddef.h>
#include <stdint.h>
#include "postgresql.h"

int LLVMFuzzerTestOneInput(const uint8_t *data, size_t size) {
    /* Missing global_init and uses old postgresql_process without flags */
    postgresql_process(data, size);
    return 0;
}
