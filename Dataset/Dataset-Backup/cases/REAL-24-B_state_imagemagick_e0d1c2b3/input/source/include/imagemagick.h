#ifndef IMAGEMAGICK_H
#define IMAGEMAGICK_H
#include <stddef.h>
typedef struct imagemagick_ctx {
    int state;
    int initialized;  /* added: must call imagemagick_init() first */
    void *priv;
} imagemagick_ctx_t;
int imagemagick_init(imagemagick_ctx_t *ctx);
int imagemagick_run(imagemagick_ctx_t *ctx, const void *buf, size_t len);
void imagemagick_destroy(imagemagick_ctx_t *ctx);
#endif
