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
 * @file src/mhd2/mhd_tls_certs_list.h
 * @brief  Structures for certificate list management
 * @author Karlson2k (Evgeny Grin)
 */

#ifndef MHD_TLS_CERTS_LIST_H
#define MHD_TLS_CERTS_LIST_H 1

#include "mhd_sys_options.h"

#ifndef MHD_SUPPORT_HTTPS
#  error This header should be used only if HTTPS is enabled
#endif

#include "mhd_dlinked_list.h"

#include "mhd_str_types.h"

#include "mhd_tls_choice.h"

#include "mhd_locksrw.h"

#include "mhd_tls_cred_ptr.h"

struct mhd_TlsCertEntry; /* Forward declaration */

/**
 * Inter-list links for the @a mhd_TlsCertEntry structure
 */
mhd_DLINKEDL_LINKS_DEF (mhd_TlsCertEntry);

/**
 * The certificate entry for a specific domain name
 */
struct mhd_TlsCertEntry
{
  /**
   * The name of the domain.
   * NULL if it matches everything.
   */
  struct MHD_StringNullable domain;
  /**
   * The certificate data for the @a domain
   */
  union mhd_TlsCredDataPtr cert_data;
  /**
   * Links to other entries in the @a certs list
   */
  mhd_DLNKDL_LINKS (mhd_TlsCertEntry, certs);
};

/**
 * The list of @a mhd_TlsCertEntry entries
 */
mhd_DLINKEDL_LIST_DEF (mhd_TlsCertEntry);

/**
 * List of certificates
 */
struct mhd_TlsCertsList
{
#ifdef MHD_SUPPORT_THREADS
  /**
   * RW-lock protecting access to the @a certs certificate list
   */
  mhd_lockrw certs_lock;
#endif /* MHD_SUPPORT_THREADS */
  /**
   * The certificates list
   */
  mhd_DLNKDL_LIST (mhd_TlsCertEntry, certs);
};

#endif /* ! MHD_TLS_CERTS_LIST_H */
