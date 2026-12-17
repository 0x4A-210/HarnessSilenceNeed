#ifndef OPENSSL_H
#define OPENSSL_H
#include <stddef.h>
#include <stdint.h>
#define OPENSSL_MAX_SIZE (64 * 1024 * 1024)
#define OPENSSL_MIN_VERSION 2
int openssl_parse(const uint8_t *data, size_t len);
#endif
