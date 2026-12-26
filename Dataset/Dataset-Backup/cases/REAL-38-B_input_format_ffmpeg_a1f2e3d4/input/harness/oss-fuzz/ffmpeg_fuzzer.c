#include <stdint.h>
#include <stddef.h>
#include "ffmpeg.h"

int LLVMFuzzerTestOneInput(const uint8_t *data, size_t size) {
    /* NOTE: harness does not validate magic bytes — misses new rejection paths */
    ffmpeg_parse(data, size);
    return 0;
}
