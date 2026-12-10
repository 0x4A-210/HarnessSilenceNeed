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
 * @file src/mhd2/sha512_256_mbedtls.c
 * @brief  Wrapper for SHA-512/256 calculation performed by mbedTLS library
 * @author Karlson2k (Evgeny Grin)
 * @author Christian Grothoff
 */

#include "mhd_sys_options.h"

/* mbedTLS does not natively support SHA-512/256: the backend initialises
   SHA-512 and overrides the internal hash state with the SHA-512/256 initial
   values, which requires access to private context members. The definition
   must precede the mbedTLS header so that the private members are visible. */
#ifndef MBEDTLS_ALLOW_PRIVATE_ACCESS
#  define MBEDTLS_ALLOW_PRIVATE_ACCESS 1
#endif

#include <string.h>
#include "mhd_assert.h"
#include "mhd_static_assert.h"

#include "sha512_256_mbedtls.h"


/**
 * Start SHA-512 calculation and override the internal state with the
 * SHA-512/256 initial hash values, see FIPS PUB 180-4 clause 5.3.6.2.
 *
 * mbedTLS does not natively support SHA-512/256, so the SHA-512 machinery is
 * reused with a different initial state.
 *
 * @param ctx the calculation context, must be already initialised
 */
static MHD_FN_PAR_NONNULL_ALL_ void
mtls_set_sha512_256_iv (struct mhd_Sha512_256CtxMtls *ctx)
{
  static const uint64_t iv_sha512_256[8] = {
    UINT64_C (0x22312194FC2BF72C), UINT64_C (0x9F555FA3C84C64C2),
    UINT64_C (0x2393B86B6F53B151), UINT64_C (0x963877195940EABD),
    UINT64_C (0x96283EE2A88EFFE3), UINT64_C (0xBE5E1E2553863992),
    UINT64_C (0x2B0199FC2C85B8AA), UINT64_C (0x0EB72DDC81C52CA2)
  };

  /* The second argument must be zero to start SHA-512 (not SHA-384) */
  ctx->ext_error = (0 != mbedtls_sha512_starts (&(ctx->mbed_ctx),
                                                0));
  if (ctx->ext_error)
    return;

  mhd_STATIC_ASSERT_STMT (
    sizeof(ctx->mbed_ctx.state) == sizeof(iv_sha512_256),
    "The mbedTLS SHA-512 state and SHA-512/256 IV sizes must match");
  memcpy (ctx->mbed_ctx.state,
          iv_sha512_256,
          sizeof(iv_sha512_256));
}


MHD_INTERNAL MHD_FN_PAR_NONNULL_ALL_ MHD_FN_PAR_OUT_ (1) void
mhd_SHA512_256_mtls_init (struct mhd_Sha512_256CtxMtls *ctx)
{
  mbedtls_sha512_init (&(ctx->mbed_ctx));
  mtls_set_sha512_256_iv (ctx);
}


MHD_INTERNAL MHD_FN_PAR_NONNULL_ALL_ MHD_FN_PAR_INOUT_ (1) void
mhd_SHA512_256_mtls_reset (struct mhd_Sha512_256CtxMtls *ctx)
{
  if (ctx->ext_error)
    return;

  mtls_set_sha512_256_iv (ctx);
}


MHD_INTERNAL MHD_FN_PAR_NONNULL_ALL_ MHD_FN_PAR_INOUT_ (1)
MHD_FN_PAR_IN_SIZE_ (3, 2) void
mhd_SHA512_256_mtls_update (struct mhd_Sha512_256CtxMtls *restrict ctx,
                            size_t size,
                            const void *restrict data)
{
#ifndef MHD_UNIT_TESTING
  mhd_assert (0 != size);
#endif

  if (ctx->ext_error)
    return;

  ctx->ext_error = (0 != mbedtls_sha512_update (&(ctx->mbed_ctx),
                                                (const unsigned char *)data,
                                                size));
}


MHD_INTERNAL MHD_FN_PAR_NONNULL_ALL_ MHD_FN_PAR_INOUT_ (1)
MHD_FN_PAR_OUT_ (2) void
mhd_SHA512_256_mtls_finish (
  struct mhd_Sha512_256CtxMtls *restrict ctx,
  uint8_t digest[MHD_FN_PAR_FIX_ARR_SIZE_ (mhd_SHA512_256_DIGEST_SIZE)])
{
  uint8_t full_digest[64]; /* SHA-512 produces 64 bytes */

  if (ctx->ext_error)
    return;

  ctx->ext_error = (0 != mbedtls_sha512_finish (&(ctx->mbed_ctx),
                                                (unsigned char *)full_digest));
  if (ctx->ext_error)
    return;

  /* SHA-512/256 is the leftmost 256 bits of SHA-512 computed with the
     SHA-512/256 initial values. */
  memcpy (digest,
          full_digest,
          mhd_SHA512_256_DIGEST_SIZE);
}


MHD_INTERNAL MHD_FN_PAR_NONNULL_ALL_ MHD_FN_PAR_INOUT_ (1) void
mhd_SHA512_256_mtls_deinit (struct mhd_Sha512_256CtxMtls *ctx)
{
  mbedtls_sha512_free (&(ctx->mbed_ctx));
}
