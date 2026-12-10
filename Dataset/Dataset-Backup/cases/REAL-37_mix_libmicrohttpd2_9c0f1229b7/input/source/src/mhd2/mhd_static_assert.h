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
 * @file src/mhd2/mhd_static_assert.h
 * @brief  The definition of the mhd_STATIC_ASSERT_STMT() macro
 * @author Karlson2k (Evgeny Grin)
 */

#ifndef MHD_STATIC_ASSERT_H
#define MHD_STATIC_ASSERT_H 1

#include "mhd_sys_options.h"


/**
 * Fail the compilation if @a check is 'false'.
 * This macro is a statement, it can be used inside functions only.
 * @param check the integer constant expression to check
 * @param msg the string literal describing the failed check
 */
#ifdef MHD_ST_ASSERT_KEYWORD
#  define mhd_STATIC_ASSERT_STMT(check, msg) \
          do { MHD_ST_ASSERT_KEYWORD ((check), msg); } while (0)
#else  /* ! MHD_ST_ASSERT_KEYWORD */
#  define mhd_STATIC_ASSERT_STMT(check, msg)      \
          do { switch (0)                          \
               { case 0: break;                     \
                 case !!(check): (void)(msg); break; \
                 default: break; } } while (0)
#endif /* ! MHD_ST_ASSERT_KEYWORD */

#endif /* ! MHD_STATIC_ASSERT_H */
