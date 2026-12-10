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
 * @file src/mhd2/tls_open_daemon_data.h
 * @brief  The definition of OpenSSL daemon-specific data structures
 * @author Karlson2k (Evgeny Grin)
 */

#ifndef MHD_TLS_OPEN_DAEMON_DATA_H
#define MHD_TLS_OPEN_DAEMON_DATA_H 1

#include "mhd_sys_options.h"

#ifndef MHD_SUPPORT_OPENSSL
#  error This header can be used only if OpenSSL is enabled
#endif

#include "tls_open_tls_lib.h"

/**
 * The OpenSSL credentials data
 */
struct mhd_TlsOpenCredData
{
  /**
   * The certificate object
   */
  X509 *cert;
  /**
   * The private key object
   */
  EVP_PKEY *key;
  /**
   * The intermediate certificates chain object
   */
  STACK_OF (X509) * chain;
};

/**
 * The structure with daemon-specific OpenSSL data
 */
struct mhd_TlsOpenDaemonData
{
  /**
   * The library context.
   * Thanks to the library context, daemons are isolated from each other and
   * from any application context.
   */
  OSSL_LIB_CTX *libctx;

  /**
   * The server context
   */
  SSL_CTX *ctx;

  /**
   * Enabled protocols for ALPN
   */
  const unsigned char *alpn_prots;

  /**
   * The size of the data pointed by @a alpn_prots
   */
  unsigned int alpn_prots_size;

#ifdef mhd_HAVE_OPENSSL_ACME
  /**
   * The list of ACME ALPN certificates
   */
  struct mhd_TlsCertsList *acme_certs;
#endif /* mhd_HAVE_OPENSSL_ACME */
};

#endif /* ! MHD_TLS_OPEN_DAEMON_DATA_H */
