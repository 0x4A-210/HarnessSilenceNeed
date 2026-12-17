#ifndef POPPLER_H
#define POPPLER_H
#include <stddef.h>
typedef struct poppler_ctx {
    int state;
    int initialized;  /* added: must call poppler_init() first */
    void *priv;
} poppler_ctx_t;
int poppler_init(poppler_ctx_t *ctx);
int poppler_run(poppler_ctx_t *ctx, const void *buf, size_t len);
void poppler_destroy(poppler_ctx_t *ctx);
#endif
