#ifndef LIBXML2_H
#define LIBXML2_H
#include <stddef.h>
#include <stdint.h>
#define LIBXML2_MAX_SIZE (64 * 1024 * 1024)
#define LIBXML2_MIN_VERSION 2
int libxml2_parse(const uint8_t *data, size_t len);
#endif
