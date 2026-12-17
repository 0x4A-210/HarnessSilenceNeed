#ifndef GHOSTSCRIPT_H
#define GHOSTSCRIPT_H
#include <stddef.h>
typedef struct ghostscript_ctx {
    int state;
    int initialized;  /* added: must call ghostscript_init() first */
    void *priv;
} ghostscript_ctx_t;
int ghostscript_init(ghostscript_ctx_t *ctx);
int ghostscript_run(ghostscript_ctx_t *ctx, const void *buf, size_t len);
void ghostscript_destroy(ghostscript_ctx_t *ctx);
#endif
