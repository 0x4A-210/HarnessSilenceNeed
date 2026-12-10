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
 * @file src/tests/client_server/mhdt_tmpfile.h
 * @brief  MHD test framework temporary file helpers
 * @author Karlson2k (Evgeny Grin)
 */
#ifndef MHDT_TMPFILE_H
#define MHDT_TMPFILE_H 1

#include "mhd_sys_options.h"

/**
 * Create a temporary file that is deleted automatically when the FD is
 * closed.
 *
 * The locations for temporary files are tried in the following order:
 * + the directory set by the "TMPDIR" environment variable (POSIX only),
 * + the directories set by the "TMP" and the "TEMP" environment variables,
 * + the current directory,
 * + the directory specified by the P_tmpdir macro, if defined (POSIX only),
 * + the "/tmp" directory (POSIX only),
 * + the directory set by the "USERPROFILE" environment variable (W32 only),
 * + and the system default directory for temporary files (W32 only).
 * The locations that are unset, too long, duplicated or not usable are
 * skipped.
 *
 * @return the FD of the created file on success,
 *         -1 if the file cannot be created in any of the locations
 */
int
MHDT_create_tmpfile (void);

#endif /* ! MHDT_TMPFILE_H */
