/* SPDX-License-Identifier: LGPL-2.1-or-later OR (GPL-2.0-or-later WITH eCos-exception-2.0) */
/*
  This file is part of GNU libmicrohttpd.
  Copyright (C) 2024-2025 Evgeny Grin (Karlson2k)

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
 * @file src/mhd2/tls_gnu_conn_data.h
 * @brief  The definition of GnuTLS connection-specific data structures
 * @author Karlson2k (Evgeny Grin)
 */

#ifndef MHD_TLS_GNU_CONN_DATA_H
#define MHD_TLS_GNU_CONN_DATA_H 1

#include "mhd_sys_options.h"

#ifndef MHD_SUPPORT_GNUTLS
#  error This header can be used only if GnuTLS is enabled
#endif

#include "tls_gnu_tls_lib.h"

#include "sys_bool_type.h"

#ifdef mhd_HAVE_GNUTLS_ACME
#  include "mhd_tls_cred_ptr.h"
struct mhd_TlsGnuCredData;      /* Forward declaration */
#endif /* mhd_HAVE_GNUTLS_ACME */

#ifndef NDEBUG
struct mhd_TlsGnuConnDebug
{
  bool is_inited;
  bool is_tls_handshake_completed;
  bool is_finished;
  bool is_failed;
};
#endif /* ! NDEBUG */

/**
 * The structure with connection-specific GnuTLS data
 */
struct mhd_TlsGnuConnData
{
  /**
   * GnuTLS session data
   */
  gnutls_session_t sess;

  /**
   * 'true' if received EOF (the remote side initiated shutting down)
   */
  bool rmt_shut_tls_wr;

#ifdef mhd_HAVE_GNUTLS_ACME
  /**
   * The ACME credentials referenced by the GnuTLS session.
   * Only the @a acme_cred.gnu member is used for GnuTLS; it is NULL if the
   * connection does not use ACME credentials.
   */
  union mhd_TlsCredDataPtr acme_cred;
  /**
   * Pointer to the daemon's TLS data.
   * NULL if no ACME credentials were available during connection
   * initialisation.
   */
  const struct mhd_TlsGnuDaemonData *d_tls;
  /**
   * 'true' if the ClientHello message has been processed
   * Used mainly for detection of second ClientHello after TLS 1.3 HRR
   */
  bool clienthello_processed;
#endif /* mhd_HAVE_GNUTLS_ACME */

#ifndef NDEBUG
  /**
   * Debugging data
   */
  struct mhd_TlsGnuConnDebug dbg;
#endif /* ! NDEBUG */
};

#endif /* ! MHD_TLS_GNU_CONN_DATA_H */
