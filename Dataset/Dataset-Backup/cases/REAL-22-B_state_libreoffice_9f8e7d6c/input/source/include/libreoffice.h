#ifndef LIBREOFFICE_H
#define LIBREOFFICE_H
#include <stddef.h>
typedef struct libreoffice_ctx {
    int state;
    int initialized;  /* added: must call libreoffice_init() first */
    void *priv;
} libreoffice_ctx_t;
int libreoffice_init(libreoffice_ctx_t *ctx);
int libreoffice_run(libreoffice_ctx_t *ctx, const void *buf, size_t len);
void libreoffice_destroy(libreoffice_ctx_t *ctx);
#endif
