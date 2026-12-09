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
 * @file src/mhd2/mhd_tls_internal.h
 * @brief  The TLS handling internal functions and data
 * @author Karlson2k (Evgeny Grin)
 */

#ifndef MHD_TLS_INTERNAL_H
#define MHD_TLS_INTERNAL_H 1

#include "mhd_sys_options.h"

#ifndef MHD_SUPPORT_HTTPS
#  error This header should be used only if HTTPS is enabled
#endif

#ifdef mhd_HAVE_TLS_ACME
#  include "sys_bool_type.h"
#  include "sys_null_macro.h"
#endif
#include "sys_sizet_type.h"

#include "mhd_str_macros.h"

#include "mhd_tls_enums.h"

/**
 * Registered ALPN value for HTTP/1.0
 */
#define mhd_ALPN_H1_0   "http/1.0"

/**
 * Registered ALPN value for HTTP/1.1
 */
#define mhd_ALPN_H1_1   "http/1.1"

/**
 * Registered ALPN value for HTTP/2
 */
#define mhd_ALPN_H2     "h2"

/**
 * Registered ALPN value for HTTP/3
 */
#define mhd_ALPN_H3     "h3"

/**
 * The length of #mhd_ALPN_H1_0
 */
#define mhd_ALPN_H1_0_LEN       mhd_SSTR_LEN (mhd_ALPN_H1_0)

/**
 * The length of #mhd_ALPN_H1_1
 */
#define mhd_ALPN_H1_1_LEN       mhd_SSTR_LEN (mhd_ALPN_H1_1)

/**
 * The length of #mhd_ALPN_H2_1
 */
#define mhd_ALPN_H2_LEN         mhd_SSTR_LEN (mhd_ALPN_H2)

/**
 * The length of #mhd_ALPN_H2_1
 */
#define mhd_ALPN_H3_LEN         mhd_SSTR_LEN (mhd_ALPN_H3)

#ifdef mhd_HAVE_TLS_ACME
/**
 * Registered ALPN value for ACME TLS-ALPN-01 challenge
 */
#  define mhd_ALPN_ACME   "acme-tls/1"
/**
 * The length of #mhd_ALPN_ACME
 */
#  define mhd_ALPN_ACME_LEN       mhd_SSTR_LEN (mhd_ALPN_ACME)
#endif /* mhd_HAVE_TLS_ACME */

/**
 * Decode provided ALPN identifier
 * @param alpn_id_size the size in bytes of the @a alpn_id
 * @param alpn_id the ALPN identifier, does not need to be zero-terminated,
 *                could be NULL
 * @return the decoded protocol,
 *         #mhd_TLS_ALPN_PROT_NOT_SELECTED if @a alpn_id is NULL,
 *         #mhd_TLS_ALPN_PROT_ERROR if @a alpn_id does not match any known
 *                                  string identifier,
 */
MHD_INTERNAL enum mhd_TlsAlpnProt
mhd_tls_alpn_decode_n (size_t alpn_id_size,
                       const unsigned char *alpn_id)
MHD_FN_PAR_NONNULL_IF_NONZERO_ (2, 1)
MHD_FN_PAR_IN_SIZE_ (2, 1);


#ifdef mhd_HAVE_TLS_ACME

#  if defined(_MSC_FULL_VER)
#    pragma warning(push)
/* Disable C4505 "unreferenced local function has been removed" */
#    pragma warning(disable:4505)
#  endif /* _MSC_FULL_VER */

struct mhd_TlsCertsList;        /* Forward declaration */
union mhd_TlsCredDataPtr;       /* Forward declaration */

/**
 * State of an incremental ACME TLS-ALPN-01 ClientHello check.
 *
 * Initialise with #mhd_tls_acme_check_ext_init() before checking the first
 * extension, update with #mhd_tls_acme_check_ext() for each extension, and
 * finalise with #mhd_tls_acme_check_ext_finish().
 */
struct mhd_TlsClientHelloAcmeCheckData
{
  /**
   * 'true' if the ClientHello cannot be an ACME TLS-ALPN-01 challenge
   */
  bool is_rejected;
  /**
   * 'true' if the ClientHello has an ALPN extension containing only
   * #mhd_ALPN_ACME
   */
  bool alpn_match;

  /**
   * The credentials selected by the SNI extension, or NULL if none are
   * selected.
   * @warning While this pointer is non-NULL, the ACME certificate list remains
   *          read-locked.
   */
  const union mhd_TlsCredDataPtr *acme_cred;

  /**
   * The list of ACME certificates to check against
   */
  struct mhd_TlsCertsList *certs_list;
};

/**
 * Check whether the provided ALPN extension data contains only the
 * ACME TLS-ALPN-01 protocol, as required by RFC 8737, section 3.
 *
 * @param ext_alpn_data_size the size in bytes of the @p ext_alpn_data
 * @param ext_alpn_data the complete ALPN extension data
 * @return 'true' if the provided ALPN extension data is the ACME TLS-ALPN-01
 *         challenge,
 *         'false' otherwise
 */
MHD_INTERNAL bool
mhd_tls_acme_check_ext_alpn (size_t ext_alpn_data_size,
                             const unsigned char *ext_alpn_data)
MHD_FN_PAR_NONNULL_ALL_ MHD_FN_PAR_IN_SIZE_ (2, 1);

/**
 * Check whether the provided SNI extension data has exactly one host name,
 * which is in the list of the expected host names for the ACME TLS-ALPN-01
 * challenge.
 *
 * @param ext_sni_data_size the size in bytes of the @p ext_sni_data
 * @param ext_sni_data the complete SNI extension data
 * @param acme_certs the list of ACME certificates to check against
 * @return NULL if the provided SNI extension data does not match,
 *         a non-NULL pointer to the matching ACME credentials otherwise
 * @warning If a non-NULL pointer is returned, the daemon's ACME certificate
 *          list remains read-locked and must be unlocked with
 *          #mhd_daemon_acme_cert_r_unlock().
 */
MHD_INTERNAL const union mhd_TlsCredDataPtr *
mhd_tls_acme_check_ext_sni (size_t ext_sni_data_size,
                            const unsigned char *ext_sni_data,
                            struct mhd_TlsCertsList *acme_certs)
MHD_FN_MUST_CHECK_RESULT_ MHD_FN_PAR_NONNULL_ALL_ MHD_FN_PAR_IN_SIZE_ (2, 1);

/**
 * Initialise the state of an ACME TLS-ALPN-01 ClientHello check.
 *
 * @param[out] check the state structure to initialise
 * @param certs_list the list of ACME certificates
 */
mhd_static_inline MHD_FN_PAR_OUT_ (1) void
mhd_tls_acme_check_ext_init (
  struct mhd_TlsClientHelloAcmeCheckData *restrict check,
  struct mhd_TlsCertsList *restrict certs_list)
{
  check->is_rejected = false;
  check->alpn_match = false;
  check->acme_cred = (const union mhd_TlsCredDataPtr *)NULL;
  check->certs_list = certs_list;
}


/**
 * Process one TLS ClientHello extension while checking for an
 * ACME TLS-ALPN-01 challenge.
 *
 * Call this function in extension order for every extension in the ClientHello
 * message.
 *
 * @param ext_id the extension identifier
 * @param ext_data_size the size in bytes of the @p ext_data
 * @param ext_data the complete extension data
 * @param[in,out] check the structure to keep the state of the check
 * @return 'true' if the extension matches the required form and checking
 *         should continue,
 *         'false' if the ClientHello cannot be an ACME TLS-ALPN-01 challenge
 */
MHD_INTERNAL bool
mhd_tls_acme_check_ext (unsigned int ext_id,
                        size_t ext_data_size,
                        const unsigned char *ext_data,
                        struct mhd_TlsClientHelloAcmeCheckData *restrict check)
MHD_FN_PAR_NONNULL_ALL_ MHD_FN_PAR_IN_SIZE_ (3, 2) MHD_FN_PAR_INOUT_ (4);

/**
 * Finalise the check of the TLS ClientHello extensions for
 * the ACME TLS-ALPN-01 challenge.
 *
 * This function must be called after all extensions in the ClientHello message
 * have been processed or when checking stopped after a rejection.
 *
 * @param check the structure that keeps the state of the check
 * @param parse_succeeded set to 'true' if the ClientHello was successfully
 *                        parsed,
 *                        set to 'false' if parsing of the ClientHello failed
 * @return non-NULL if the ClientHello message is recognised as a TLS-ALPN-01
 *         challenge and the ACME credentials are selected,
 *         NULL otherwise
 * @warning If a non-NULL pointer is returned, the daemon's ACME certificate
 *          list remains read-locked and must be unlocked with
 *          #mhd_daemon_acme_cert_r_unlock().
 */
MHD_INTERNAL const union mhd_TlsCredDataPtr *
mhd_tls_acme_check_ext_finish (
  struct mhd_TlsClientHelloAcmeCheckData *restrict check,
  bool parse_succeeded)
MHD_FN_PAR_NONNULL_ALL_ MHD_FN_PAR_INOUT_ (1);


#  ifdef mhd_HAVE_TLS_MHD_CLIENTHELLO_BODY_PARSE
/**
 * Parse the entire TLS ClientHello message body and check whether it is the
 * ACME TLS-ALPN-01 challenge.
 *
 * @param body_size the size in bytes of the @p body
 * @param body the TLS ClientHello message body, not including the handshake
 *             header
 * @param acme_certs the list of ACME certificates to check against
 * @return non-NULL if the ClientHello message is recognised as a TLS-ALPN-01
 *         challenge and the ACME credentials are selected,
 *         NULL otherwise
 * @warning If a non-NULL pointer is returned, the daemon's ACME certificate
 *          list remains read-locked and must be unlocked with
 *          #mhd_daemon_acme_cert_r_unlock().
 */
MHD_INTERNAL const union mhd_TlsCredDataPtr *
mhd_tls_acme_check_clienthello_body (
  size_t body_size,
  const unsigned char *restrict body,
  struct mhd_TlsCertsList *restrict acme_certs)
MHD_FN_MUST_CHECK_RESULT_ MHD_FN_PAR_NONNULL_ALL_ MHD_FN_PAR_IN_SIZE_ (2, 1);
#  endif /* mhd_HAVE_TLS_MHD_CLIENTHELLO_BODY_PARSE */

#  if defined(_MSC_FULL_VER)
/* Restore warnings */
#    pragma warning(pop)
#  endif /* _MSC_FULL_VER */

#endif /* mhd_HAVE_TLS_ACME */

#endif /* ! MHD_TLS_INTERNAL_H */
