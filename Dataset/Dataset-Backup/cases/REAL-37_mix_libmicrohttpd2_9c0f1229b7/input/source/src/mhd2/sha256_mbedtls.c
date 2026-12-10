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
 * @file src/mhd2/sha256_mbedtls.c
 * @brief  Wrapper for SHA-256 calculation performed by mbedTLS library
 * @author Karlson2k (Evgeny Grin)
 * @author Christian Grothoff
 */

#include "mhd_sys_options.h"

#include "mhd_assert.h"

#include "sha256_mbedtls.h"


MHD_INTERNAL MHD_FN_PAR_NONNULL_ALL_ MHD_FN_PAR_OUT_ (1) void
mhd_SHA256_mtls_init (struct mhd_Sha256CtxMtls *ctx)
{
  mbedtls_sha256_init (&(ctx->mbed_ctx));
  /* The second argument must be zero to calculate SHA-256 (not SHA-224) */
  ctx->ext_error = (0 != mbedtls_sha256_starts (&(ctx->mbed_ctx),
                                                0));
}


MHD_INTERNAL MHD_FN_PAR_NONNULL_ALL_ MHD_FN_PAR_INOUT_ (1) void
mhd_SHA256_mtls_reset (struct mhd_Sha256CtxMtls *ctx)
{
  if (ctx->ext_error)
    return;

  /* The second argument must be zero to calculate SHA-256 (not SHA-224) */
  ctx->ext_error = (0 != mbedtls_sha256_starts (&(ctx->mbed_ctx),
                                                0));
}


MHD_INTERNAL MHD_FN_PAR_NONNULL_ALL_ MHD_FN_PAR_INOUT_ (1)
MHD_FN_PAR_IN_SIZE_ (3, 2) void
mhd_SHA256_mtls_update (struct mhd_Sha256CtxMtls *restrict ctx,
                        size_t size,
                        const void *restrict data)
{
#ifndef MHD_UNIT_TESTING
  mhd_assert (0 != size);
#endif

  if (ctx->ext_error)
    return;

  ctx->ext_error = (0 != mbedtls_sha256_update (&(ctx->mbed_ctx),
                                                (const unsigned char *)data,
                                                size));
}


MHD_INTERNAL MHD_FN_PAR_NONNULL_ALL_ MHD_FN_PAR_INOUT_ (1)
MHD_FN_PAR_OUT_ (2) void
mhd_SHA256_mtls_finish (
  struct mhd_Sha256CtxMtls *restrict ctx,
  uint8_t digest[MHD_FN_PAR_FIX_ARR_SIZE_ (mhd_SHA256_DIGEST_SIZE)])
{
  if (ctx->ext_error)
    return;

  ctx->ext_error = (0 != mbedtls_sha256_finish (&(ctx->mbed_ctx),
                                                (unsigned char *)digest));
}


MHD_INTERNAL MHD_FN_PAR_NONNULL_ALL_ MHD_FN_PAR_INOUT_ (1) void
mhd_SHA256_mtls_deinit (struct mhd_Sha256CtxMtls *ctx)
{
  mbedtls_sha256_free (&(ctx->mbed_ctx));
}
