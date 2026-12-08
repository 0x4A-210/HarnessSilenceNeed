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
 * @file src/mhd2/md5_builtin.h
 * @brief  Calculation of MD5 digest, built-in implementation
 * @author Karlson2k (Evgeny Grin)
 */

#ifndef MHD_MD5_BUILTIN_H
#define MHD_MD5_BUILTIN_H 1

#include "mhd_sys_options.h"

#include "sys_base_types.h"

/**
 * Number of bits in single MD5 word.
 */
#define mhd_MD5_WORD_SIZE_BITS (32)

/**
 * Number of bytes in single MD5 word.
 */
#define mhd_MD5_BYTES_IN_WORD (mhd_MD5_WORD_SIZE_BITS / 8)

/**
 * Hash is kept internally as four 32-bit words.
 * This is the intermediate hash size, used while computing the final digest.
 */
#define mhd_MD5_HASH_SIZE_WORDS (4)

/**
 * Size of MD5 resulting digest in bytes.
 * This is the final digest size, not the intermediate hash.
 */
#define mhd_MD5_DIGEST_SIZE_WORDS mhd_MD5_HASH_SIZE_WORDS

#ifndef mhd_MD5_DIGEST_SIZE
/**
 * Size of MD5 resulting digest in bytes
 * This is the final digest size, not the intermediate hash.
 */
#  define mhd_MD5_DIGEST_SIZE \
          (mhd_MD5_DIGEST_SIZE_WORDS * mhd_MD5_BYTES_IN_WORD)
#endif

/**
 * Size of MD5 single processing block in bits.
 */
#define mhd_MD5_BLOCK_SIZE_BITS 512

/**
 * Size of MD5 single processing block in bytes.
 */
#define mhd_MD5_BLOCK_SIZE (mhd_MD5_BLOCK_SIZE_BITS / 8)

/**
 * Size of MD5 single processing block in words.
 */
#define mhd_MD5_BLOCK_SIZE_WORDS \
        (mhd_MD5_BLOCK_SIZE_BITS / mhd_MD5_WORD_SIZE_BITS)


/**
 * MD5 calculation context
 */
struct mhd_Md5CtxBlti
{
  uint32_t H[mhd_MD5_HASH_SIZE_WORDS];          /**< Intermediate hash value / digest at end of calculation */
  uint32_t buffer[mhd_MD5_BLOCK_SIZE_WORDS];    /**< MD5 input data buffer */
  uint64_t count;                               /**< number of bytes, mod 2^64 */
};

/**
 * Indicates whether struct mhd_Md5CtxBlti has an 'ext_error' member.
 *
 * Set to '0' when the structure has no 'ext_error' member.
 */
#define mhd_MD5_BLTI_EXT_ERROR_FLAG 0

/**
 * Initialise the context for MD5 calculation.
 *
 * This function must not be called more than once for @a ctx without an
 * intervening #mhd_MD5_blti_deinit().
 *
 * @param ctx the calculation context
 */
MHD_INTERNAL void
mhd_MD5_blti_init (struct mhd_Md5CtxBlti *ctx)
MHD_FN_PAR_NONNULL_ALL_ MHD_FN_PAR_OUT_ (1);

/**
 * Add a portion of data to the MD5 calculation.
 *
 * @param ctx the calculation context
 * @param size number of bytes in @a data, must not be 0
 * @param data bytes to add to hash
 */
MHD_INTERNAL void
mhd_MD5_blti_update (struct mhd_Md5CtxBlti *restrict ctx,
                     size_t size,
                     const void *restrict data)
MHD_FN_PAR_NONNULL_ALL_ MHD_FN_PAR_INOUT_ (1) MHD_FN_PAR_IN_SIZE_ (3, 2);

/**
 * Finalise the MD5 calculation and return the digest.
 *
 * @param ctx the calculation context
 * @param[out] digest set to the hash, must be #mhd_MD5_DIGEST_SIZE bytes
 */
MHD_INTERNAL void
mhd_MD5_blti_finish (
  struct mhd_Md5CtxBlti *restrict ctx,
  uint8_t digest[MHD_FN_PAR_FIX_ARR_SIZE_ (mhd_MD5_DIGEST_SIZE)])
MHD_FN_PAR_NONNULL_ALL_ MHD_FN_PAR_INOUT_ (1) MHD_FN_PAR_OUT_ (2);

/**
 * Reset the context for a new MD5 calculation.
 *
 * This function may be called only after #mhd_MD5_blti_finish(). If the context
 * is subsequently reused for a new calculation, this function must be called
 * before starting that calculation.
 *
 * @param ctx the calculation context
 */
#define mhd_MD5_blti_reset(ctx) mhd_MD5_blti_init((ctx))

/**
 * Deinitialise the MD5 calculation context.
 *
 * After calling this function, @a ctx can be reinitialised with
 * #mhd_MD5_blti_init().
 *
 * @param ctx the calculation context
 */
#define mhd_MD5_blti_deinit(ctx) ((void) (ctx))

/**
 * Indicates whether #mhd_MD5_blti_deinit() is a real function or a no-op.
 *
 * Set to '1' as #mhd_MD5_blti_deinit() is a no-op.
 */
#define mhd_MD5_BLTI_DEINIT_NOOP_FLAG 1

#endif /* MHD_MD5_BUILTIN_H */
