#ifndef SQLITE_H
#define SQLITE_H
#include <stddef.h>
#include <stdint.h>
#define SQLITE_MAX_SIZE (64 * 1024 * 1024)
#define SQLITE_MIN_VERSION 2
int sqlite_parse(const uint8_t *data, size_t len);
#endif
