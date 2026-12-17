#include <stdint.h>
#include <stddef.h>
#include "libevent.h"

int LLVMFuzzerTestOneInput(const uint8_t *data, size_t size) {
    /* NOTE: old two-argument call; new API requires flags parameter */
    libevent_process(data, size);  /* compile error after change */
    return 0;
}
