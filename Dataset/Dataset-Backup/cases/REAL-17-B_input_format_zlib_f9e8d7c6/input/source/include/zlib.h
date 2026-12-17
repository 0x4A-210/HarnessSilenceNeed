#ifndef ZLIB_H
#define ZLIB_H
#include <stddef.h>
#include <stdint.h>
#define ZLIB_MAX_SIZE (64 * 1024 * 1024)
#define ZLIB_MIN_VERSION 2
int zlib_parse(const uint8_t *data, size_t len);
#endif
