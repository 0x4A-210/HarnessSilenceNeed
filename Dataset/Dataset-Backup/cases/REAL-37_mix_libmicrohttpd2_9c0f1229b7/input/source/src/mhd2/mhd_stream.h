/* SPDX-License-Identifier: LGPL-2.1-or-later OR (GPL-2.0-or-later WITH eCos-exception-2.0) */
/*
  This file is part of GNU libmicrohttpd.
  Copyright (C) 2025 Evgeny Grin (Karlson2k)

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
 * @file src/mhd2/mhd_stream.h
 * @brief  The definition of the MHD_Stream type and helper macros
 * @author Karlson2k (Evgeny Grin)
 */

#ifndef MHD_STREAM_H
#define MHD_STREAM_H 1

#include "mhd_sys_options.h"

#include "mhd_handle_tag.h"

/**
 * The HTTP stream data.
 * For HTTP/1.x this information held in MHD_Connection structure
 */
struct MHD_Stream
{
#ifdef mhd_MULTI_HTTP_VER_BUILD
  /**
   * The handle tag.
   * Must be the first member, see #mhd_HandleTag.
   * Always indicates HTTP/1.x for this structure.
   */
  struct mhd_HandleTag tag;
#else  /* ! mhd_MULTI_HTTP_VER_BUILD */
  char dummy; /* C has no empty structures */
#endif /* ! mhd_MULTI_HTTP_VER_BUILD */
};

#define mhd_STRM_IS_HTTP2(stream)       mhd_HNDL_IS_HTTP2 (stream)

#endif /* ! MHD_STREAM_H */
