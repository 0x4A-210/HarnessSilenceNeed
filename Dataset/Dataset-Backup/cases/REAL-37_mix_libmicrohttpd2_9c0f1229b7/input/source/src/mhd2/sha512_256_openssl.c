/* SPDX-License-Identifier: LGPL-2.1-or-later OR (GPL-2.0-or-later WITH eCos-exception-2.0) */
/*
  This file is part of GNU libmicrohttpd.
  Copyright (C) 2026 Evgeny Grin (Karlson2k)
  Copyright (C) 2025 Christian Grothoff

  GNU libmicrohttpd is free software; you can redistribute it and/or
  modify it under the terms of the GNU Lesser General Public
  License as published by the Free Software Foundation; either
  version 2.1 of the License, or (at your option) any later version.

  GNU libmicrohttpd is distributed in the hope that it will be useful,
  but WITHOUT ANY WARRANTY; without even the implied warranty of
  MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the GNU
  Lesser General Public License for more details.

  Alternatively, you can redistribute GNU libmicrohttpd and/or
  modify it under the terms of the GNU General Public License as
  published by the Free Software Foundation; either version 2 of
  the License, or (at your option) any later version, together
  with the eCos exception, as follows:

    As a special exception, if other files instantiate templates or
    use macros or inline functions from this file, or you compile this
    file and link it with other works to produce a work based on this
    file, this file does not by itself cause the resulting work to be
    covered by the GNU General Public License. However the source code
    for this file must still be made available in accordance with
    section (3) of the GNU General Public License v2.

    This exception does not invalidate any other reasons why a work
    based on this file might be covered by the GNU General Public
    License.

  You should have received copies of the GNU Lesser General Public
  License and the GNU General Public License along with this library;
  if not, see <https://www.gnu.org/licenses/>.
*/

/**
 * @file src/mhd2/sha512_256_openssl.c
 * @brief  Wrapper for SHA-512/256 calculation performed by OpenSSL backend
 * @author Karlson2k (Evgeny Grin)
 * @author Christian Grothoff
 */

#include "mhd_sys_options.h"

#include "mhd_assert.h"

#include <openssl/evp.h>

#include "sha512_256_openssl.h"


MHD_INTERNAL MHD_FN_PAR_NONNULL_ALL_ MHD_FN_PAR_OUT_ (1) void
mhd_SHA512_256_ossl_init (struct mhd_Sha512_256CtxOssl *ctx)
{
  ctx->ossl_ctx = EVP_MD_CTX_new ();
  ctx->ext_error = (NULL == ctx->ossl_ctx);

  mhd_SHA512_256_ossl_reset (ctx);
}


MHD_INTERNAL MHD_FN_PAR_NONNULL_ALL_ MHD_FN_PAR_INOUT_ (1) void
mhd_SHA512_256_ossl_reset (struct mhd_Sha512_256CtxOssl *ctx)
{
  if (ctx->ext_error)
    return;

  mhd_assert (NULL != ctx->ossl_ctx);

  ctx->ext_error = (0 == EVP_DigestInit_ex (ctx->ossl_ctx,
                                            EVP_sha512_256 (),
                                            NULL));
}


MHD_INTERNAL MHD_FN_PAR_NONNULL_ALL_ MHD_FN_PAR_INOUT_ (1)
MHD_FN_PAR_IN_SIZE_ (3, 2) void
mhd_SHA512_256_ossl_update (struct mhd_Sha512_256CtxOssl *restrict ctx,
                            size_t size,
                            const void *restrict data)
{
#ifndef MHD_UNIT_TESTING
  mhd_assert (0 != size);
#endif

  if (ctx->ext_error)
    return;

  mhd_assert (NULL != ctx->ossl_ctx);

  ctx->ext_error = (0 == EVP_DigestUpdate (ctx->ossl_ctx,
                                           data,
                                           size));
}


MHD_INTERNAL MHD_FN_PAR_NONNULL_ALL_ MHD_FN_PAR_INOUT_ (1)
MHD_FN_PAR_OUT_ (2) void
mhd_SHA512_256_ossl_finish (
  struct mhd_Sha512_256CtxOssl *restrict ctx,
  uint8_t digest[MHD_FN_PAR_FIX_ARR_SIZE_ (mhd_SHA512_256_DIGEST_SIZE)])
{
  if (!ctx->ext_error)
  {
#ifndef NDEBUG
    unsigned int len;

    mhd_assert (NULL != ctx->ossl_ctx);

    ctx->ext_error = (0 == EVP_DigestFinal_ex (ctx->ossl_ctx,
                                               digest,
                                               &len));
    mhd_assert ((ctx->ext_error) || (mhd_SHA512_256_DIGEST_SIZE == len));
#else
    ctx->ext_error = (0 == EVP_DigestFinal_ex (ctx->ossl_ctx,
                                               digest,
                                               NULL));
#endif
  }
}


MHD_INTERNAL MHD_FN_PAR_NONNULL_ALL_ MHD_FN_PAR_INOUT_ (1) void
mhd_SHA512_256_ossl_deinit (struct mhd_Sha512_256CtxOssl *ctx)
{
  EVP_MD_CTX_free (ctx->ossl_ctx);
  ctx->ossl_ctx = NULL;
}
