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
 * @file src/mhd2/mhd_tls_acme_func.h
 * @brief  Internal header for ALPN challenge functions for ACME protocol
 * @author Karlson2k (Evgeny Grin)
 */

#ifndef MHD_TLS_ACME_FUNC_H
#define MHD_TLS_ACME_FUNC_H 1

#include "mhd_sys_options.h"

#ifndef MHD_SUPPORT_HTTPS
#  error This file can be used only with TLS support enabled
#endif
#ifndef MHD_SUPPORT_ACME
#  error This file can be used only with ACME support enabled
#endif

#include "sys_bool_type.h"
#include "sys_sizet_type.h"

#include "mhd_tls_choice.h"

#include "mhd_status_code_int.h"

struct MHD_Daemon;              /* Forward declaration */
struct mhd_TlsCertsList;        /* Forward declaration */

#ifdef mhd_HAVE_TLS_ACME
/**
 * Initialise daemon ACME certificates data.
 * Must be called only for daemons with TLS/HTTPS support enabled
 * @param d the daemon to initialise
 * @return #MHD_SC_OK on success,
 *         error code otherwise
 */
MHD_INTERNAL mhd_StatusCodeInt
mhd_daemon_acme_certs_init (struct MHD_Daemon *d)
MHD_FN_PAR_NONNULL_ALL_ MHD_FN_MUST_CHECK_RESULT_;

/**
 * De-initialise daemon ACME certificates data
 *
 * Must be called only if #mhd_daemon_acme_certs_init() has been called
 * earlier.
 * @param d the daemon to de-initialise
 */
MHD_INTERNAL void
mhd_daemon_acme_certs_deinit (struct MHD_Daemon *d)
MHD_FN_PAR_NONNULL_ALL_;

#else  /* ! mhd_HAVE_TLS_ACME */
#  define mhd_daemon_acme_certs_init(d)   ((void)(d), 0)
#  define mhd_daemon_acme_certs_deinit(d) ((void)d)
#endif /* ! mhd_HAVE_TLS_ACME */

/**
 * Get the list of ACME certificates for the daemon
 * @param d the daemon to get the list of ACME certificates for
 * @return pointer to the list of ACME certificates (valid until
 *         the daemon @p d is de-initialised)
 */
MHD_INTERNAL struct mhd_TlsCertsList *
mhd_daemon_get_acme_certs (struct MHD_Daemon *d)
MHD_FN_PAR_NONNULL_ALL_ MHD_FN_RETURNS_NONNULL_;

/**
 * Quick check whether the daemon has any ACME certificates
 *
 * @param acme_certs the list of ACME certificates to check
 * @return 'true' if the list @p acme_certs has any ACME certificate,
 *         'false' otherwise
 */
MHD_INTERNAL bool
mhd_daemon_has_acme_certs (struct mhd_TlsCertsList *restrict acme_certs)
MHD_FN_PAR_NONNULL_ALL_;

/**
 * Get ACME certificate for specified DNS domain name.
 *
 * When function returns non-NULL pointer the data in the daemon remains
 * locked.
 * Function #mhd_daemon_acme_cert_r_unlock() must be called when certificate
 * data is processed.
 *
 * @param acme_certs the list of ACME certificates to search in
 * @param domain_len the number of characters in @p domain, must not be zero
 * @param domain the domain name indicated by the client, does not need to be
 *               zero-terminated
 * @return NULL if no ACME certificate was assigned to the requested @p domain,
 *         pointer to ACME certificate data (valid until unlock function
 *         #mhd_daemon_acme_cert_r_unlock() is called)
 */
MHD_INTERNAL const union mhd_TlsCredDataPtr *
mhd_daemon_acme_cert_get_r_lock (struct mhd_TlsCertsList *restrict acme_certs,
                                 size_t domain_len,
                                 const char *restrict domain)
MHD_FN_MUST_CHECK_RESULT_ MHD_FN_PAR_NONNULL_ALL_ MHD_FN_PAR_IN_SIZE_ (3, 2);

/**
 * This function must be called after each successful (return is non-NULL) call
 * of #mhd_daemon_acme_cert_get_r_lock() function.
 *
 * @param acme_certs the list of ACME certificates to search in
 */
MHD_INTERNAL void
mhd_daemon_acme_cert_r_unlock (struct mhd_TlsCertsList *restrict acme_certs)
MHD_FN_PAR_NONNULL_ALL_;


#endif /* ! MHD_TLS_ACME_FUNC_H */
