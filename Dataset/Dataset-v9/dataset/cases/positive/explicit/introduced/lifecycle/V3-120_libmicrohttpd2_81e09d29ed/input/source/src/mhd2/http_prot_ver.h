/* SPDX-License-Identifier: LGPL-2.1-or-later OR (GPL-2.0-or-later WITH eCos-exception-2.0) */
/*
  This file is part of GNU libmicrohttpd.
  Copyright (C) 2021-2024 Evgeny Grin (Karlson2k)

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
 * @file src/mhd2/http_prot_ver.h
 * @brief  The definition of the HTTP versions enum
 * @author Karlson2k (Evgeny Grin)
 */

#ifndef MHD_HTTP_PROT_VER_H
#define MHD_HTTP_PROT_VER_H 1

#include "mhd_sys_options.h"

#ifndef MHD_HTTP_PROTOCOL_VER_DEFINED

/**
 * @brief HTTP protocol versions
 * @defgroup versions HTTP versions
 * @{
 */
enum MHD_FIXED_ENUM_MHD_SET_ MHD_HTTP_ProtocolVersion
{
  MHD_HTTP_VERSION_INVALID = 0  /**< Invalid/unrecognised HTTP version */
  ,
  MHD_HTTP_VERSION_1_0 = 10     /**< HTTP/1.0 */
  ,
  MHD_HTTP_VERSION_1_1 = 11     /**< HTTP/1.1 */
  ,
  MHD_HTTP_VERSION_1_2P = 19    /**< HTTP/1.2 - HTTP/1.9 */
  ,
  MHD_HTTP_VERSION_2 = 20       /**< HTTP/2 */
  ,
  MHD_HTTP_VERSION_3 = 30       /**< HTTP/3 */
  ,
  MHD_HTTP_VERSION_FUTURE = 255 /**< Future HTTP version */
};


#  define MHD_HTTP_PROTOCOL_VER_DEFINED 1
#endif /* ! MHD_HTTP_PROTOCOL_VER_DEFINED */

/**
 * Check whether version of HTTP protocol is supported as HTTP/1.x
 */
#define MHD_HTTP_VERSION_IS_1X(v) \
        ((MHD_HTTP_VERSION_1_0 <= (v)) && (MHD_HTTP_VERSION_1_2P >= (v)))

/**
 * Check whether version of HTTP protocol is supported like version 1.1
 */
#define MHD_HTTP_VERSION_IS_LIKE_11(v) \
        ((MHD_HTTP_VERSION_1_1 <= (v)) && (MHD_HTTP_VERSION_1_2P >= (v)))

/**
 * Check whether version of HTTP protocol is valid
 */
#define MHD_HTTP_VERSION_IS_VALID(v) \
        (((MHD_HTTP_VERSION_1_0 <= (v)) && (MHD_HTTP_VERSION_3 >= (v))) || \
         (MHD_HTTP_VERSION_FUTURE == (v)))

#endif /* ! MHD_HTTP_PROT_VER_H */
