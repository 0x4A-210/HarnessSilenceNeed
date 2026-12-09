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
 * @file src/mhd2/mhd_tls_internal.c
 * @brief  The TLS handling internal functions
 * @author Karlson2k (Evgeny Grin)
 */

#include "mhd_sys_options.h"

#include "sys_null_macro.h"
#include "sys_sizet_type.h"

#include <string.h>

#include "mhd_assert.h"
#include "mhd_unreachable.h"

#ifdef mhd_HAVE_TLS_ACME
#  include "mhd_tls_acme_func.h"
#endif
#include "mhd_tls_internal.h"

MHD_INTERNAL
MHD_FN_PAR_NONNULL_IF_NONZERO_ (2, 1)
MHD_FN_PAR_IN_SIZE_ (2, 1) enum mhd_TlsAlpnProt
mhd_tls_alpn_decode_n (size_t alpn_id_size,
                       const unsigned char *alpn_id)
{
  mhd_assert ((NULL != alpn_id) || (0u == alpn_id_size));

  if (NULL == alpn_id)
    return mhd_TLS_ALPN_PROT_NOT_SELECTED;

#ifdef MHD_SUPPORT_HTTP2
  if ((alpn_id_size == mhd_ALPN_H2_LEN)
      && (0 == memcmp (alpn_id,
                       mhd_ALPN_H2,
                       mhd_ALPN_H2_LEN)))
    return mhd_TLS_ALPN_PROT_HTTP2;
#endif /* MHD_SUPPORT_HTTP2 */

  if ((alpn_id_size == mhd_ALPN_H1_1_LEN)
      && (0 == memcmp (alpn_id,
                       mhd_ALPN_H1_1,
                       mhd_ALPN_H1_1_LEN)))
    return mhd_TLS_ALPN_PROT_HTTP1_1;

  if ((alpn_id_size == mhd_ALPN_H1_0_LEN)
      && (0 == memcmp (alpn_id,
                       mhd_ALPN_H1_0,
                       mhd_ALPN_H1_0_LEN)))
    return mhd_TLS_ALPN_PROT_HTTP1_0;

  mhd_UNREACHABLE_D ("ALPN can negotiate only one of the provided values");

  return mhd_TLS_ALPN_PROT_ERROR;
}


#ifdef mhd_HAVE_TLS_ACME
static const unsigned char expected_acme_alpn[] = {
  0x00, mhd_ALPN_ACME_LEN + 1u,       /* ProtocolNameList length */
  mhd_ALPN_ACME_LEN,                  /* ProtocolName length */
  'a', 'c', 'm', 'e', '-', 't', 'l', 's', '/', '1'
};

MHD_INTERNAL MHD_FN_PAR_NONNULL_ALL_ MHD_FN_PAR_IN_SIZE_ (2, 1) bool
mhd_tls_acme_check_ext_alpn (size_t ext_alpn_data_size,
                             const unsigned char *ext_alpn_data)
{
  if (sizeof(expected_acme_alpn) != ext_alpn_data_size)
    return false;
  return (0 == memcmp (ext_alpn_data,
                       expected_acme_alpn,
                       sizeof(expected_acme_alpn)));
}


/* Sanity check */
#  if SIZEOF_SIZE_T < 2
#    error Unsupported size_t size, must be at least 2 bytes
#  endif

/**
 * Read value as big-endian 16-bit unsigned integer
 * @param data the data to read, must be at least 2 bytes long
 * @return the value
 */
mhd_static_inline size_t
get_uint16_be (const unsigned char data[MHD_FN_PAR_FIX_ARR_SIZE_ (2)])
{
  return (size_t)(((unsigned int)data[0]) << 8u) | data[1];
}


MHD_INTERNAL MHD_FN_MUST_CHECK_RESULT_ MHD_FN_PAR_NONNULL_ALL_
MHD_FN_PAR_IN_SIZE_ (2, 1) const union mhd_TlsCredDataPtr *
mhd_tls_acme_check_ext_sni (size_t ext_sni_data_size,
                            const unsigned char *ext_sni_data,
                            struct mhd_TlsCertsList *acme_certs)
{
  size_t sni_list_size;
  size_t name_size;

  /* Complete ServerNameList must be exactly:
     + uint16  list_size
     + uint8   name_type (0x00 for host_name)
     + uint16  name_size
     + uint8[] name (not zero-terminated) */

  if (ext_sni_data_size < 2u + 1u + 2u + 1u) /* list_size + name_type + name_size, 1 for at least one byte of name */
    return NULL; /* Too short for ServerNameList */

  sni_list_size = get_uint16_be (ext_sni_data);
  if (ext_sni_data_size - 2u != sni_list_size)
    return NULL;  /* List size does not match the actual data size */

  if (ext_sni_data[2] != 0x00)
    return NULL;  /* Not a host_name type */

  name_size = get_uint16_be (ext_sni_data + 3);
  if (sni_list_size - 3u != name_size)
    return NULL;  /* Not exactly one complete server name */

  return mhd_daemon_acme_cert_get_r_lock (acme_certs,
                                          name_size,
                                          (const char *)(ext_sni_data + 5u));
}


MHD_INTERNAL MHD_FN_PAR_NONNULL_ALL_ MHD_FN_PAR_IN_SIZE_ (3, 2)
MHD_FN_PAR_INOUT_ (4) bool
mhd_tls_acme_check_ext (unsigned int ext_id,
                        size_t ext_data_size,
                        const unsigned char *ext_data,
                        struct mhd_TlsClientHelloAcmeCheckData *restrict check)
{
  if (check->is_rejected)
    return false; /* Already rejected, no need to check further */

  switch (ext_id)
  {
  case 0u:      /* server_name extension */
    check->is_rejected = (NULL != check->acme_cred);

    if (!check->is_rejected)
    {
      check->acme_cred = mhd_tls_acme_check_ext_sni (ext_data_size,
                                                     ext_data,
                                                     check->certs_list);
      check->is_rejected = (NULL == check->acme_cred);
    }
    break;

  case 16u:     /* ALPN extension */
    check->alpn_match =
      (!check->alpn_match) /* Only one ALPN extension is allowed */
      && mhd_tls_acme_check_ext_alpn (ext_data_size,
                                      ext_data);
    check->is_rejected = !check->alpn_match;
    break;

  default:      /* Other extensions are ignored for ACME check */
    break;
  }

  if ((NULL != check->acme_cred)
      && check->is_rejected)
  {
    mhd_daemon_acme_cert_r_unlock (check->certs_list);
    check->acme_cred = NULL;
  }

  /* If rejected: no need to check that for other extensions */
  return !check->is_rejected;
}


MHD_INTERNAL MHD_FN_PAR_NONNULL_ALL_ MHD_FN_PAR_INOUT_ (1)
const union mhd_TlsCredDataPtr *
mhd_tls_acme_check_ext_finish (
  struct mhd_TlsClientHelloAcmeCheckData *restrict check,
  bool parse_succeeded)
{
  bool is_acme;

  is_acme = parse_succeeded
            && !check->is_rejected
            && (NULL != check->acme_cred)
            && check->alpn_match;

  if (!is_acme && (NULL != check->acme_cred))
  {
    mhd_daemon_acme_cert_r_unlock (check->certs_list);
    check->acme_cred = NULL;
  }

  mhd_assert (is_acme || (NULL == check->acme_cred));
  mhd_assert (!is_acme || (NULL != check->acme_cred));

  return check->acme_cred;
}


#  ifdef mhd_HAVE_TLS_MHD_CLIENTHELLO_BODY_PARSE

MHD_INTERNAL MHD_FN_MUST_CHECK_RESULT_ MHD_FN_PAR_NONNULL_ALL_
MHD_FN_PAR_IN_SIZE_ (2, 1) const union mhd_TlsCredDataPtr *
mhd_tls_acme_check_clienthello_body (
  size_t body_size,
  const unsigned char *restrict body,
  struct mhd_TlsCertsList *restrict acme_certs)
{
  static const size_t min_ext_block_size =
    (2u + 2u + sizeof(expected_acme_alpn)) /* ALPN extension size */
    + (2u + 2u + (2u + 1u + 2u + 1u)); /* Minimal SNI size */
  size_t pos;
  size_t elements_size;
  struct mhd_TlsClientHelloAcmeCheckData check;

  /* Complete ClientHello body must be exactly:
     + uint16     legacy_version
     + uint8[32]  random
     + uint8      legacy_session_id_length
     + uint8[]    legacy_session_id
     + uint16     cipher_suites_length
     + uint16[]   cipher_suites
     + uint8      compression_methods_length
     + uint8[]    compression_methods
     + uint16     extensions_length
     + uint8[]    extensions */

  pos = 0u;
  if (2u + 32u + 1u + 2u + 1u + 2u
      + min_ext_block_size > body_size)
    return NULL; /* Too short for ClientHello body with ACME ALPN challenge */
  if (0x03u != body[pos])
    return NULL; /* Legacy version is not TLS 1.x */
  if (0x01u > body[pos + 1u])
    return NULL; /* Legacy version is not TLS 1.0 or higher */

  pos += 2u;  /* legacy_version */

  pos += 32u; /* random */

  elements_size = (size_t)body[pos];  /* legacy_session_id_length */
  pos += 1u;  /* legacy_session_id_length */
  if (elements_size > body_size - pos)
    return NULL; /* Too short for legacy_session_id */
  pos += elements_size; /* legacy_session_id */

  if (2u > body_size - pos)
    return NULL; /* Too short for cipher_suites_length */
  elements_size = get_uint16_be (body + pos); /* cipher_suites_length */
  pos += 2u;  /* cipher_suites_length */
  if (elements_size > body_size - pos)
    return NULL; /* Too short for cipher_suites */
  pos += elements_size; /* cipher_suites */

  if (1u > body_size - pos)
    return NULL; /* Too short for compression_methods_length */
  elements_size = (size_t)body[pos];  /* compression_methods_length */
  pos += 1u;  /* compression_methods_length */
  if (elements_size > body_size - pos)
    return NULL; /* Too short for compression_methods */
  pos += elements_size; /* compression_methods */

  if (2u > body_size - pos)
    return NULL; /* Too short for extensions_length */
  elements_size = get_uint16_be (body + pos); /* extensions_length */
  pos += 2u;  /* extensions_length */
  if (min_ext_block_size > elements_size)
    return NULL; /* No space for minimal ACME TLS-ALPN-01 challenge extensions */
  if (elements_size != body_size - pos)
    return NULL; /* Too short for extensions or extra bytes at the end */

  mhd_tls_acme_check_ext_init (&check,
                               acme_certs);

  /* Extensions body is a sequence of extensions.
     Each extension is:
     + uint16  ext_id
     + uint16  ext_data_size
     + uint8[] ext_data */
  do
  {
    unsigned int ext_id;
    size_t ext_data_size;
    ext_id = (unsigned int)get_uint16_be (body + pos);
    pos += 2u; /* ext_id */
    ext_data_size = get_uint16_be (body + pos);
    pos += 2u; /* ext_data_size */
    if (ext_data_size > body_size - pos)
    {
      --pos; /* Force "unprocess" to indicate a broken extension */
      break; /* Broken extension, larger than data available */
    }
    if (!mhd_tls_acme_check_ext (ext_id,
                                 ext_data_size,
                                 body + pos,
                                 &check))
      break; /* Rejected, no need to check further extensions */
    pos += ext_data_size; /* ext_data */
  } while (body_size - (2u + 2u) >= pos); /* 2 bytes for ext_id and 2 bytes for ext_data_size */

  return mhd_tls_acme_check_ext_finish (&check,
                                        (body_size == pos)); /* No broken extensions */
}


#  endif /* mhd_HAVE_TLS_MHD_CLIENTHELLO_BODY_PARSE */

#endif /* mhd_HAVE_TLS_ACME */
