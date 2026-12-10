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
 * @file src/mhd2/tls_open_conn_data.h
 * @brief  The definition of OpenSSL connection-specific data structures
 * @author Karlson2k (Evgeny Grin)
 */

#ifndef MHD_TLS_OPEN_CONN_DATA_H
#define MHD_TLS_OPEN_CONN_DATA_H 1

#include "mhd_sys_options.h"

#ifndef MHD_SUPPORT_OPENSSL
#  error This header can be used only if OpenSSL is enabled
#endif

#include "tls_open_tls_lib.h"

#include "sys_bool_type.h"

#ifndef NDEBUG
struct mhd_TlsOpenConnDebug
{
  bool is_inited;
  bool is_tls_handshake_completed;
  bool is_failed;
};
#endif /* ! NDEBUG */

/**
 * The structure with connection-specific OpenSSL data
 */
struct mhd_TlsOpenConnData
{
  /**
   * OpenSSL session data
   */
  SSL *sess;

  /**
   * 'true' if sent TLS shutdown "alert"
   */
  bool shut_tls_wr_sent;

  /**
   * 'true' if received EOF (the remote side initiated shutting down)
   */
  bool shut_tls_wr_received;

#ifdef mhd_HAVE_OPENSSL_ACME
  /**
   * 'true' if the connection is used for ACME ALPN challenge
   */
  bool is_acme;
  /**
   * 'true' if the ClientHello message has been processed
   * Used mainly for detection of second ClientHello after TLS 1.3 HRR
   */
  bool clienthello_processed;
#endif /* mhd_HAVE_OPENSSL_ACME */

#ifndef NDEBUG
  /**
   * Debugging data
   */
  struct mhd_TlsOpenConnDebug dbg;
#endif /* ! NDEBUG */
};

#endif /* ! MHD_TLS_OPEN_CONN_DATA_H */
