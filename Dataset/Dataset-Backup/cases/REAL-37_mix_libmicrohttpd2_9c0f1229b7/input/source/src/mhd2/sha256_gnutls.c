/* SPDX-License-Identifier: LGPL-2.1-or-later OR (GPL-2.0-or-later WITH eCos-exception-2.0) */
/*
  This file is part of GNU libmicrohttpd.
  Copyright (C) 2022-2026 Evgeny Grin (Karlson2k)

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
 * @file src/mhd2/sha256_gnutls.c
 * @brief  Wrapper for SHA-256 calculation performed by GnuTLS backend
 * @author Karlson2k (Evgeny Grin)
 */

#include "mhd_sys_options.h"

#include <gnutls/crypto.h>
#include "mhd_assert.h"

#include "sha256_gnutls.h"


MHD_INTERNAL MHD_FN_PAR_NONNULL_ALL_ MHD_FN_PAR_OUT_ (1) void
mhd_SHA256_gtls_init (struct mhd_Sha256CtxGtls *ctx)
{
  ctx->handle = NULL;
  ctx->ext_error = gnutls_hash_init (&ctx->handle,
                                     GNUTLS_DIG_SHA256);
  if ((0 != ctx->ext_error) && (NULL != ctx->handle))
  {
    /* GnuTLS may return an initialisation error and set the handle at the
       same time. Such a handle cannot be used for calculations.
       Note: GnuTLS may also return an error and NOT set the handle. */
    mhd_SHA256_gtls_deinit (ctx);
  }

  /* If handle is NULL, the error must be set */
  mhd_assert ((NULL != ctx->handle) || (0 != ctx->ext_error));
  /* If error is set, the handle must be NULL */
  mhd_assert ((0 == ctx->ext_error) || (NULL == ctx->handle));
}


MHD_INTERNAL MHD_FN_PAR_NONNULL_ALL_ MHD_FN_PAR_INOUT_ (1)
MHD_FN_PAR_IN_SIZE_ (3, 2) void
mhd_SHA256_gtls_update (struct mhd_Sha256CtxGtls *restrict ctx,
                        size_t size,
                        const void *restrict data)
{
#ifndef MHD_UNIT_TESTING
  mhd_assert (0 != size);
#endif

  if (0 == ctx->ext_error)
    ctx->ext_error = gnutls_hash (ctx->handle,
                                  data,
                                  size);
}


MHD_INTERNAL MHD_FN_PAR_NONNULL_ALL_ MHD_FN_PAR_INOUT_ (1)
MHD_FN_PAR_OUT_ (2) void
mhd_SHA256_gtls_finish (
  struct mhd_Sha256CtxGtls *restrict ctx,
  uint8_t digest[MHD_FN_PAR_FIX_ARR_SIZE_ (mhd_SHA256_DIGEST_SIZE)])
{
  if (0 == ctx->ext_error)
    gnutls_hash_output (ctx->handle,
                        digest);
}


MHD_INTERNAL MHD_FN_PAR_NONNULL_ALL_
MHD_FN_PAR_INOUT_ (1) void
mhd_SHA256_gtls_deinit (struct mhd_Sha256CtxGtls *ctx)
{
  if (NULL != ctx->handle)
  {
    gnutls_hash_deinit (ctx->handle,
                        NULL);
    ctx->handle = NULL;
  }
}
