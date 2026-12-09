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
 * @file src/mhd2/mhd_sha512_256.h
 * @brief  Simple wrapper for selecting the SHA-512/256 implementation backend
 *
 * Usage: declare a context as 'struct mhd_Sha512_256Ctx', then call
 * mhd_SHA512_256_init(), mhd_SHA512_256_update() (any number of times) and
 * mhd_SHA512_256_finish() to get the digest. Reuse the context with
 * mhd_SHA512_256_reset() or release it with mhd_SHA512_256_deinit(). With some
 * backends an operation can fail; check with mhd_SHA512_256_has_err().
 *
 * @author Karlson2k (Evgeny Grin)
 */

#ifndef MHD_SHA512_256_H
#define MHD_SHA512_256_H 1

#include "mhd_sys_options.h"

#ifndef MHD_SUPPORT_SHA512_256
#  error This file must be used only when SHA-512/256 is enabled
#endif

#include "mhd_macro_concat.h"

#if defined(MHD_SHA512_256_OPENSSL)
#  include "sha512_256_openssl.h"

/**
 * The hashing backend identifier for function names
 */
#  define mhd_SHA512_256_FUNC_NAME_ID ossl
/**
 * The hashing backend identifier for data names
 */
#  define mhd_SHA512_256_DATA_NAME_ID Ossl
/**
 * The hashing backend identifier for macro names
 */
#  define mhd_SHA512_256_MACRO_NAME_ID OSSL

#elif defined(MHD_SHA512_X_MBEDTLS)
#  include "sha512_256_mbedtls.h"

/**
 * The hashing backend identifier for function names
 */
#  define mhd_SHA512_256_FUNC_NAME_ID mtls
/**
 * The hashing backend identifier for data names
 */
#  define mhd_SHA512_256_DATA_NAME_ID Mtls
/**
 * The hashing backend identifier for macro names
 */
#  define mhd_SHA512_256_MACRO_NAME_ID MTLS
#elif defined(MHD_SHA512_256_BUILTIN)
#  include "sha512_256_builtin.h"

/**
 * The hashing backend identifier for function names
 */
#  define mhd_SHA512_256_FUNC_NAME_ID blti
/**
 * The hashing backend identifier for data names
 */
#  define mhd_SHA512_256_DATA_NAME_ID Blti
/**
 * The hashing backend identifier for macro names
 */
#  define mhd_SHA512_256_MACRO_NAME_ID BLTI
#else
#  error No SHA-512/256 implementation enabled
#endif

#if mhd_SHA512_256_DIGEST_SIZE != 32
#  error Wrong value of mhd_SHA512_256_DIGEST_SIZE
#endif

/**
 * Form the name of the function specific to the selected hashing backend
 */
#define mhd_SHA512_256_FUNC(name_suffix)    \
        mhd_MACRO_CONCAT3 (mhd_SHA512_256_,mhd_SHA512_256_FUNC_NAME_ID, \
                           name_suffix)

/**
 * Form the name of the macro specific to the selected hashing backend
 */
#define mhd_SHA512_256_MACRO(name_suffix)    \
        mhd_MACRO_CONCAT3 (mhd_SHA512_256_,mhd_SHA512_256_MACRO_NAME_ID, \
                           name_suffix)

/**
 * Struct tag of the calculation context for the selected SHA-512/256 backend
 */
#define mhd_Sha512_256Ctx \
        mhd_MACRO_CONCAT (mhd_Sha512_256Ctx,mhd_SHA512_256_DATA_NAME_ID)


#if 0 != mhd_SHA512_256_MACRO (_EXT_ERROR_FLAG)
/**
 * Indicates that SHA-512/256 hashing or initialisation may result in an error
 */
#  define mhd_SHA512_256_HAS_EXT_ERROR 1
/**
 * 'true' if the hashing backend has reported an error
 */
#  define mhd_SHA512_256_has_err(ctx) (!!((ctx)->ext_error))
/**
 * Get the error number reported by hashing backend (zero if no error)
 */
#  define mhd_SHA512_256_get_err(ctx) ((int)((ctx)->ext_error))
#else
#  define mhd_SHA512_256_has_err(ctx) (((void) (ctx)), !!0)
/**
 * Get the error number (zero if no error)
 */
#  define mhd_SHA512_256_get_err(ctx) ((int)(0))
#endif

/**
 * Initialise the context for SHA-512/256 calculation.
 *
 * This function must not be called more than once for @a ctx without an
 * intervening #mhd_SHA512_256_deinit().
 *
 * Whether or not an error is reported, #mhd_SHA512_256_deinit() must be
 * called for @a ctx once this function has returned.
 *
 * For backends that track errors (see #mhd_SHA512_256_has_err()), the error
 * state is set according to the result: cleared on success, set on failure.
 *
 * @param ctx the calculation context
 */
#define mhd_SHA512_256_init(ctx) mhd_SHA512_256_FUNC(_init) ((ctx))

/**
 * Add a portion of data to the SHA-512/256 calculation.
 *
 * For backends that track errors (see #mhd_SHA512_256_has_err()), this does
 * nothing if @a ctx already has a recorded error, and records an error on
 * failure.
 *
 * @param ctx the calculation context
 * @param size number of bytes in @a data, must not be 0
 * @param data bytes to add to hash
 */
#define mhd_SHA512_256_update(ctx, size, data) \
        mhd_SHA512_256_FUNC(_update) ((ctx),(size),(data))

/**
 * Finalise the SHA-512/256 calculation and return the digest.
 *
 * For backends that track errors (see #mhd_SHA512_256_has_err()), this does
 * nothing if @a ctx already has a recorded error, and may record an error on
 * failure.
 *
 * @param ctx the calculation context
 * @param[out] digest set to the hash, must be #mhd_SHA512_256_DIGEST_SIZE bytes
 */
#define mhd_SHA512_256_finish(ctx, digest) \
        mhd_SHA512_256_FUNC(_finish) ((ctx),(digest))

/**
 * Reset the context for a new SHA-512/256 calculation.
 *
 * This function may be called only after #mhd_SHA512_256_finish(). If the
 * context is subsequently reused for a new calculation, this function must be
 * called before starting that calculation.
 *
 * For backends that track errors (see #mhd_SHA512_256_has_err()), this does
 * nothing if @a ctx already has a recorded error, and may record an error on
 * failure.
 *
 * @param ctx the calculation context
 */
#define mhd_SHA512_256_reset(ctx) mhd_SHA512_256_FUNC(_reset) ((ctx))

/**
 * Finalise the SHA-512/256 calculation, return the digest and reset the
 * context.
 *
 * For backends that track errors (see #mhd_SHA512_256_has_err()): if @a ctx
 * already has a recorded error, this does nothing and the error is preserved.
 * Otherwise, an error is recorded in @a ctx if either the finalisation or the
 * reset fails. A recorded error is never cleared by this macro.
 *
 * @param ctx the calculation context
 * @param[out] digest set to the hash, must be #mhd_SHA512_256_DIGEST_SIZE bytes
 */
#define mhd_SHA512_256_finish_reset(ctx, digest) \
        (mhd_SHA512_256_finish((ctx),(digest)), mhd_SHA512_256_reset((ctx)))

/**
 * Deinitialise the SHA-512/256 calculation context.
 *
 * After calling this function, @a ctx can be reinitialised with
 * #mhd_SHA512_256_init().
 *
 * For backends that track errors (see #mhd_SHA512_256_has_err()), the recorded
 * error state is preserved.
 *
 * @param ctx the calculation context
 */
#define mhd_SHA512_256_deinit(ctx) mhd_SHA512_256_FUNC(_deinit) ((ctx))

/**
 * Finalise the SHA-512/256 calculation, return the digest and deinitialise
 * the context.
 *
 * For backends that track errors (see #mhd_SHA512_256_has_err()): if @a ctx
 * already has a recorded error, the error is preserved. Otherwise, an error is
 * recorded in @a ctx if the finalisation fails.
 *
 * @param ctx the calculation context
 * @param[out] digest set to the hash, must be #mhd_SHA512_256_DIGEST_SIZE bytes
 */
#define mhd_SHA512_256_finish_deinit(ctx, digest) \
        (mhd_SHA512_256_finish((ctx),(digest)), mhd_SHA512_256_deinit((ctx)))

#if 0 == mhd_SHA512_256_MACRO (_DEINIT_NOOP_FLAG)
/**
 * Indicates that #mhd_SHA512_256_deinit() is a real function that must be
 * called.
 */
#  define mhd_SHA512_256_HAS_DEINIT
#endif


#endif /* MHD_SHA512_256_H */
