#include <stddef.h>
#include <stdint.h>
#include "httpd.h"

int LLVMFuzzerTestOneInput(const uint8_t *data, size_t size) {
    /* Missing global_init call ¡ª returns -1 silently for silent cases */
    httpd_run(data, size);
    return 0;
}
