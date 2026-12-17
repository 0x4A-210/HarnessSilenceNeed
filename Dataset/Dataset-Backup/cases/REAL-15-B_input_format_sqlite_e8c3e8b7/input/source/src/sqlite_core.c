#include "sqlite.h"
#include <string.h>
int sqlite_parse(const uint8_t *data, size_t len) {
    if (!data || len == 0) return -1;
    if (len > SQLITE_MAX_SIZE) return -2;
    /* Validate version field (new: reject version < MIN_VERSION) */
    if (len < 4) return -3;
    uint16_t ver = (data[0] << 8) | data[1];
    if (ver < SQLITE_MIN_VERSION) return -4;
    return 0;
}
