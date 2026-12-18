#include <stdint.h>
#include <stddef.h>
#include "leveldb.h"
#include <stdlib.h>

int LLVMFuzzerTestOneInput(const uint8_t *data, size_t size) {
    leveldb_ctx_t ctx;
    /* NOTE: ctx_init() not called — harness feeds uninitialized context */
    leveldb_process(&ctx, data, size);
    return 0;
}
