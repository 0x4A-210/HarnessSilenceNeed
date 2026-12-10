/* SPDX-License-Identifier: LGPL-2.1-or-later OR (GPL-2.0-or-later WITH eCos-exception-2.0) */
/*
  This file is part of GNU libmicrohttpd.
  Copyright (C) 2026 Evgeny Grin (Karlson2k)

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
 * @file src/mhd2/mhd_handle_tag.h
 * @brief  The handle tag and the related macros
 * @author Karlson2k (Evgeny Grin)
 *
 * The public handles (#MHD_Request, #MHD_Stream) are used for both HTTP/1.x
 * and HTTP/2 data. The actual type is detected by the leading member, which
 * is the same in both halves of every such pair.
 */

#ifndef MHD_HANDLE_TAG_H
#define MHD_HANDLE_TAG_H 1

#include "mhd_sys_options.h"

#include "sys_bool_type.h"

/* Note: HTTP/1.x support is mandatory in the current code */

/* Sanity check */
#ifndef mhd_MULTI_HTTP_VER_BUILD
#  ifdef MHD_SUPPORT_HTTP2
#    error MHD_SUPPORT_HTTP2 is defined, but mhd_MULTI_HTTP_VER_BUILD is not
#  endif
#else  /* ! mhd_MULTI_HTTP_VER_BUILD */
#  ifndef MHD_SUPPORT_HTTP2
#    error mhd_MULTI_HTTP_VER_BUILD is defined, but MHD_SUPPORT_HTTP2 is not
#  endif
#endif /* ! mhd_MULTI_HTTP_VER_BUILD */

#ifdef mhd_MULTI_HTTP_VER_BUILD
/**
 * The handle tag.
 *
 * MUST be the first member of both halves of every pair: #MHD_Request and
 * #mhd_H2RequestData, #MHD_Stream and #mhd_H2Stream.
 * Do not access the members directly, use #mhd_HNDL_IS_HTTP2() and
 * the related macros.
 */
struct mhd_HandleTag
{
  /**
   * 'true' for HTTP/2 handles, 'false' for HTTP/1.x handles
   */
  bool is_http2;
};

/**
 * Get the pointer to the tag of the handle.
 * A pointer to a structure points to its initial member, therefore the tag of
 * any half of the pair is reachable by this conversion.
 */
#  define mhd_HNDL_TAG_(handle) \
        ((const struct mhd_HandleTag *) (const void *) (handle))

/**
 * Check whether the handle is an HTTP/2 handle
 */
#  define mhd_HNDL_IS_HTTP2(handle)     (mhd_HNDL_TAG_ (handle)->is_http2)

/**
 * Set the tag of the handle to HTTP/1.x
 */
#  define mhd_HNDL_TAG_SET_HTTP1(handle) \
          ((void) ((handle)->tag.is_http2 = false))
/**
 * Set the tag of the handle to HTTP/2
 */
#  define mhd_HNDL_TAG_SET_HTTP2(handle) \
          ((void) ((handle)->tag.is_http2 = true))
#else  /* ! mhd_MULTI_HTTP_VER_BUILD */

/**
 * Check whether the handle is an HTTP/2 handle
 */
#  define mhd_HNDL_IS_HTTP2(handle)     (((void) (handle)), (! ! 0))

/**
 * Set the tag of the handle to HTTP/1.x. No-op, the tag is not used.
 */
#  define mhd_HNDL_TAG_SET_HTTP1(handle) ((void) (handle))
/**
 * Set the tag of the handle to HTTP/2. No-op, the tag is not used.
 */
#  define mhd_HNDL_TAG_SET_HTTP2(handle) ((void) (handle))
#endif /* ! mhd_MULTI_HTTP_VER_BUILD */

/**
 * Check whether the handle is an HTTP/1.x handle
 */
#define mhd_HNDL_IS_HTTP1(handle)       (! mhd_HNDL_IS_HTTP2 (handle))


#endif /* ! MHD_HANDLE_TAG_H */
