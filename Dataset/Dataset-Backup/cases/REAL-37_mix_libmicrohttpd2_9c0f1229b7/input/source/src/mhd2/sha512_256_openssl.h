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
 * @file src/mhd2/sha512_256_openssl.h
 * @brief  Wrapper declarations for SHA-512/256 calculation performed by
 *         OpenSSL backend
 * @author Karlson2k (Evgeny Grin)
 */
#ifndef MHD_SHA512_256_OPENSSL_H
#define MHD_SHA512_256_OPENSSL_H 1

#include "mhd_sys_options.h"

#include "sys_bool_type.h"
#include "sys_base_types.h"

#ifndef mhd_SHA512_256_DIGEST_SIZE
/**
 * Size of SHA-512/256 resulting digest in bytes
 * This is the final digest size, not the intermediate hash.
 */
#  define mhd_SHA512_256_DIGEST_SIZE (32)
#endif

/* Forward declaration for OpenSSL struct, to avoid including large header */
struct evp_md_ctx_st;

/**
 * SHA-512/256 calculation context
 */
struct mhd_Sha512_256CtxOssl
{
  struct evp_md_ctx_st *ossl_ctx; /**< Hash calculation handle */
  bool ext_error; /**< 'true' if the hashing backend has reported an error */
};

/**
 * Indicates whether struct mhd_Sha512_256CtxOssl has an 'ext_error' member.
 *
 * Set to '1' when the structure has an 'ext_error' member.
 */
#define mhd_SHA512_256_OSSL_EXT_ERROR_FLAG 1

/**
 * Initialise the context for SHA-512/256 calculation.
 *
 * This function must not be called more than once for @a ctx without an
 * intervening #mhd_SHA512_256_ossl_deinit().
 *
 * Whether or not an error is reported, #mhd_SHA512_256_ossl_deinit() must be
 * called for @a ctx once this function has returned.
 *
 * The error state in @a ctx is set according to the result: cleared on
 * success, set on failure.
 *
 * @param ctx the calculation context
 */
MHD_INTERNAL void
mhd_SHA512_256_ossl_init (struct mhd_Sha512_256CtxOssl *ctx)
MHD_FN_PAR_NONNULL_ALL_ MHD_FN_PAR_OUT_ (1);

/**
 * Add a portion of data to the SHA-512/256 calculation.
 *
 * If @a ctx already has a recorded error, this function does nothing.
 * Otherwise, if the operation fails, the error is recorded in @a ctx.
 *
 * @param ctx the calculation context
 * @param size number of bytes in @a data, must not be 0
 * @param data bytes to add to hash
 */
MHD_INTERNAL void
mhd_SHA512_256_ossl_update (struct mhd_Sha512_256CtxOssl *restrict ctx,
                            size_t size,
                            const void *restrict data)
MHD_FN_PAR_NONNULL_ALL_ MHD_FN_PAR_INOUT_ (1) MHD_FN_PAR_IN_SIZE_ (3, 2);

/**
 * Finalise the SHA-512/256 calculation and return the digest.
 *
 * If @a ctx already has a recorded error, this function does nothing.
 * Otherwise, if the operation fails, the error is recorded in @a ctx.
 *
 * @param ctx the calculation context
 * @param[out] digest set to the hash, must be #mhd_SHA512_256_DIGEST_SIZE bytes
 */
MHD_INTERNAL void
mhd_SHA512_256_ossl_finish (
  struct mhd_Sha512_256CtxOssl *restrict ctx,
  uint8_t digest[MHD_FN_PAR_FIX_ARR_SIZE_ (mhd_SHA512_256_DIGEST_SIZE)])
MHD_FN_PAR_NONNULL_ALL_ MHD_FN_PAR_INOUT_ (1) MHD_FN_PAR_OUT_ (2);

/**
 * Reset the context for a new SHA-512/256 calculation.
 *
 * This function may be called only after #mhd_SHA512_256_ossl_finish(). If the
 * context is subsequently reused for a new calculation, this function must be
 * called before starting that calculation.
 *
 * If @a ctx already has a recorded error, this function does nothing and the
 * error is preserved. Otherwise, if the operation fails, the error is recorded
 * in @a ctx.
 *
 * @param ctx the calculation context
 */
MHD_INTERNAL void
mhd_SHA512_256_ossl_reset (struct mhd_Sha512_256CtxOssl *ctx)
MHD_FN_PAR_NONNULL_ALL_ MHD_FN_PAR_INOUT_ (1);

/**
 * Deinitialise the SHA-512/256 calculation context.
 *
 * After calling this function, @a ctx can be reinitialised with
 * #mhd_SHA512_256_ossl_init().
 *
 * The recorded error state in @a ctx is preserved.
 *
 * @param ctx the calculation context
 */
MHD_INTERNAL void
mhd_SHA512_256_ossl_deinit (struct mhd_Sha512_256CtxOssl *ctx)
MHD_FN_PAR_NONNULL_ALL_ MHD_FN_PAR_INOUT_ (1);

/**
 * Indicates whether #mhd_SHA512_256_ossl_deinit() is a real function or a
 * no-op.
 *
 * Set to '0' as #mhd_SHA512_256_ossl_deinit() is a real function.
 */
#define mhd_SHA512_256_OSSL_DEINIT_NOOP_FLAG 0


#endif /* MHD_SHA512_256_OPENSSL_H */
