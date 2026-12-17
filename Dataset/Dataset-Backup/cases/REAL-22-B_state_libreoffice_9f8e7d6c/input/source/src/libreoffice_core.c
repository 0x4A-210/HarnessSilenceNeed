#include "libreoffice.h"
#include <stdlib.h>
#include <string.h>
int libreoffice_init(libreoffice_ctx_t *ctx) {
    if (!ctx) return -1;
    memset(ctx, 0, sizeof(*ctx));
    ctx->initialized = 1;
    return 0;
}
int libreoffice_run(libreoffice_ctx_t *ctx, const void *buf, size_t len) {
    if (!ctx || !ctx->initialized) return -1; /* guard added */
    (void)buf; (void)len;
    return 0;
}
void libreoffice_destroy(libreoffice_ctx_t *ctx) {
    if (!ctx) return;
    free(ctx->priv);
    ctx->initialized = 0;
}
