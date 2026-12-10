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
 * @file src/mhd2/mhd_assume.h
 * @brief  The definition of the mhd_ASSUME() macro
 * @author Karlson2k (Evgeny Grin)
 */

#ifndef MHD_ASSUME_H
#define MHD_ASSUME_H 1

#include "mhd_sys_options.h"

#if !defined(NDEBUG)
#  include "mhd_assert.h"
#elif !defined(MHD_ASSUME_KEYWORD) && defined(MHD_UNREACHABLE_KEYWORD)
#  include "mhd_unreachable.h"
#endif

/**
 * mhd_ASSUME() should be used in locations where the given statement is known
 * in advance to be always 'true'.
 * It gives the compiler a hint that it may assume the statement to be true,
 * helping it to optimise the code (for example, to drop impossible branches).
 * In debug builds this macro is converted to assert() to ensure that the
 * expectation is always correct.
 * The statement must have no side effects: it may not be evaluated at all in
 * non-debug builds.
 */
#ifdef NDEBUG
#  ifdef MHD_ASSUME_KEYWORD
#    if defined(__GNUC__) && (__GNUC__ + 0 >= 5) && \
  !defined(__clang__) && !defined(__llvm__)
/* GCC requires mutes of two warnings: "mixed declarations and code" and
   "'externally_visible' attribute have effect only on public objects".
   Both warnings believed to be GCC bugs and reported to GCC bugtracker:
   127043 and 127044.  */
#      define mhd_ASSUME(statement)                                    \
              do { _Pragma ("GCC diagnostic push")                     \
                   _Pragma ("GCC diagnostic ignored \"-Wattributes\"") \
                   MHD_ASSUME_KEYWORD ((statement));                   \
                  _Pragma ("GCC diagnostic pop") } while (0)
#    else  /* Not GCC or GCC < 5 */
#      define mhd_ASSUME(statement)     MHD_ASSUME_KEYWORD ((statement))
#    endif /* Not GCC or GCC < 5 */
#  elif defined(MHD_UNREACHABLE_KEYWORD)
#    define mhd_ASSUME(statement)       \
            do { if (! (statement)) mhd_UNREACHABLE (); } while (0)
#  else
#    define mhd_ASSUME(statement)       ((void) 0)
#  endif
#else
#  define mhd_ASSUME(statement)         \
          mhd_assert ((statement) && "This statement must be always 'true'")
#endif

#endif /* ! MHD_ASSUME_H */
