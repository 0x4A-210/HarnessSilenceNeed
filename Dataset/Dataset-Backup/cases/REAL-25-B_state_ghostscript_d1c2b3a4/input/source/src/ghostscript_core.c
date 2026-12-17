#include "ghostscript.h"
#include <stdlib.h>
#include <string.h>
int ghostscript_init(ghostscript_ctx_t *ctx) {
    if (!ctx) return -1;
    memset(ctx, 0, sizeof(*ctx));
    ctx->initialized = 1;
    return 0;
}
int ghostscript_run(ghostscript_ctx_t *ctx, const void *buf, size_t len) {
    if (!ctx || !ctx->initialized) return -1; /* guard added */
    (void)buf; (void)len;
    return 0;
}
void ghostscript_destroy(ghostscript_ctx_t *ctx) {
    if (!ctx) return;
    free(ctx->priv);
    ctx->initialized = 0;
}
