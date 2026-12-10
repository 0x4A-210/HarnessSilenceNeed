/* SPDX-License-Identifier: LGPL-2.1-or-later OR (GPL-2.0-or-later WITH eCos-exception-2.0) */
/*
  This file is part of GNU libmicrohttpd.
  Copyright (C) 2024 Evgeny Grin (Karlson2k)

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
 * @file src/mhd2/mhd_read_file.h
 * @brief  The declaration of mhd_read_file() function
 * @author Karlson2k (Evgeny Grin)
 */

#ifndef MHD_READ_FILE_H
#define MHD_READ_FILE_H 1

#include "mhd_sys_options.h"

#include "sys_base_types.h"

/**
 * Results of file reading
 */
enum mhd_FileReadResult
{
  /**
   * File read succeed
   */
  mhd_FILE_READ_OK = 0
  ,
  /**
   * File read failed
   */
  mhd_FILE_READ_ERROR
  ,
  /**
   * The requested offset is too large
   */
  mhd_FILE_READ_OFFSET_TOO_LARGE
  ,
  /**
   * Got "end of file"
   */
  mhd_FILE_READ_EOF
};


/**
 * Perform one iteration of data reading from the file to the provided buffer.
 *
 * This function may read the file completely or just some part of it -- the
 * amount is not controlled. Whatever is provided by the OS on a single file
 * read operation is returned.
 *
 * @param file_fd the FD of file to read
 * @param offset the offset in the file to read from
 * @param buf_size the size of the @p buf buffer, must be > 0
 * @param[out] buf the buffer to fill with the read data
 * @param[out] size_filled the pointer to variable to get the size of the data
 *                         actually put to the @p buf buffer
 * @return #mhd_FILE_READ_OK if read succeeded (the @p size_filled gets
 *         the actual read size),
 *         #mhd_FILE_READ_EOF if @p offset is at the end or after end of file,
 *         error otherwise
 */
MHD_INTERNAL enum mhd_FileReadResult
mhd_read_file (int file_fd,
               uint_fast64_t offset,
               size_t buf_size,
               char buf[MHD_FN_PAR_DYN_ARR_SIZE_ (buf_size)],
               size_t *restrict size_filled)
MHD_FN_MUST_CHECK_RESULT_ MHD_FN_PAR_NONNULL_ALL_
MHD_FN_PAR_OUT_SIZE_ (4, 3) MHD_FN_PAR_OUT_ (5);


#endif /* ! MHD_READ_FILE_H */
