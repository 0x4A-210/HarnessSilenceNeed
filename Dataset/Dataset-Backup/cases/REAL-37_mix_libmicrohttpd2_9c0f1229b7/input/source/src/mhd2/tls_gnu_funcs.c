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
 * @file src/mhd2/tls_gnu_funcs.c
 * @brief  The implementation of GnuTLS wrapper functions
 * @author Karlson2k (Evgeny Grin)
 */

#include "mhd_sys_options.h"

#include "sys_bool_type.h"
#include "sys_base_types.h"

#include "compat_calloc.h"
#include "sys_malloc.h"
#include <string.h>

#ifdef mhd_USE_TLS_DEBUG_MESSAGES
#  include <stdio.h> /* For TLS debug printing */
#endif

#include "mhd_assert.h"
#include "mhd_assume.h"
#include "mhd_predict.h"
#include "mhd_unreachable.h"

#include "mhd_socket_type.h"
#include "mhd_str_types.h"

#include "mhd_str_macros.h"
#include "mhd_arr_num_elems.h"

#include "mhd_str.h"
#include "mhd_conn_socket.h"

#include "mhd_tls_internal.h"

#include "tls_gnu_tls_lib.h"

#include "mhd_tls_ver_stct.h"

#include "tls_gnu_daemon_data.h"
#include "tls_gnu_conn_data.h"
#include "tls_gnu_funcs.h"

#include "daemon_options.h"
#include "daemon_logger.h"

#ifdef mhd_HAVE_GNUTLS_ACME
#  include "mhd_tls_acme_func.h"
#endif /* mhd_HAVE_GNUTLS_ACME */

#ifdef  mhd_TLS_GNU_DH_PARAMS_NEEDS_PKCS3
#  include "tls_dh_params.h"
#endif

#include "mhd_public_api.h"

#ifdef mhd_USE_TLS_DEBUG_MESSAGES
static void
mhd_tls_gnu_debug_print (int level, const char *msg)
{
  (void)fprintf (stderr, "## GnuTLS %02i: %s",
                 level,
                 msg);
  (void)fflush (stderr);
}


#  define mhd_DBG_PRINT_TLS_INFO_MSG(message) \
          do { (void) fprintf (stderr, "## GnuTLS info: %s\n", (message)); \
               (void) fflush (stderr);} while (0)
#  define mhd_DBG_PRINT_TLS_INFO_PARAM1(message, param) \
     do { (void) fprintf (stderr, "## GnuTLS info: " message "\n", (param)); \
          (void) fflush (stderr);} while (0)
#else  /* ! mhd_USE_TLS_DEBUG_MESSAGES */
#  define mhd_DBG_PRINT_TLS_ERRS()      ERR_clear_error ()
#  define mhd_DBG_PRINT_TLS_INFO_MSG(message)       ((void) 0)
#  define mhd_DBG_PRINT_TLS_INFO_PARAM1(message, param)  ((void) 0)
#endif /* ! mhd_USE_TLS_DEBUG_MESSAGES */

#ifdef mhd_TLS_GNU_HAS_ALPN
static const char mhd_alpn_str_http1_0[] = mhd_ALPN_H1_0;
static const char mhd_alpn_str_http1_1[] = mhd_ALPN_H1_1;
#  ifdef MHD_SUPPORT_HTTP2
static const char mhd_alpn_str_http2[] = mhd_ALPN_H2;
#  endif
#  ifdef mhd_HAVE_GNUTLS_ACME
static const char mhd_alpn_str_acme[] = mhd_ALPN_ACME;
#  endif
#  if 0 /* Disabled code */
static const char alpn_http_3[] = mhd_ALPN_H3;
#  endif
static const gnutls_datum_t mhd_alpn_dat_http1_0 = {
  (unsigned char *)mhd_DROP_CONST (mhd_alpn_str_http1_0),
  mhd_SSTR_LEN (mhd_alpn_str_http1_0)
};
static const gnutls_datum_t mhd_alpn_dat_http1_1 = {
  (unsigned char *)mhd_DROP_CONST (mhd_alpn_str_http1_1),
  mhd_SSTR_LEN (mhd_alpn_str_http1_1)
};
#  ifdef MHD_SUPPORT_HTTP2
static const gnutls_datum_t mhd_alpn_dat_http2 = {
  (unsigned char *)mhd_DROP_CONST (mhd_alpn_str_http2),
  mhd_SSTR_LEN (mhd_alpn_str_http2)
};
#  endif
#  ifdef mhd_HAVE_GNUTLS_ACME
static const gnutls_datum_t mhd_alpn_dat_acme = {
  (unsigned char *)mhd_DROP_CONST (mhd_alpn_str_acme),
  mhd_SSTR_LEN (mhd_alpn_str_acme)
};
#  endif
#endif /* mhd_TLS_GNU_HAS_ALPN */


/* ** Global initialisation / de-initialisation ** */

static bool gnutls_lib_inited = false;

MHD_INTERNAL void
mhd_tls_gnu_global_init (void)
{
#ifdef GNUTLS_VERSION
  /* Make sure that used shared GnuTLS library has least the same version as
     MHD was configured for. Fail if the version is earlier. */
  if (NULL != gnutls_check_version (GNUTLS_VERSION))
#endif
  gnutls_lib_inited = (GNUTLS_E_SUCCESS == gnutls_global_init ());

#ifdef mhd_USE_TLS_DEBUG_MESSAGES
  gnutls_global_set_log_function (&mhd_tls_gnu_debug_print);
  gnutls_global_set_log_level (2);
#endif
}


MHD_INTERNAL void
mhd_tls_gnu_global_deinit (void)
{
#ifdef mhd_USE_TLS_DEBUG_MESSAGES
  gnutls_global_set_log_level (0);
#endif

  if (gnutls_lib_inited)
    gnutls_global_deinit ();
  gnutls_lib_inited = false;
}


MHD_INTERNAL MHD_FN_PURE_ bool
mhd_tls_gnu_is_inited_fine (void)
{
  return gnutls_lib_inited;
}


/* ** Daemon initialisation / de-initialisation ** */

/**
 * Check application-provided daemon TLS settings
 * @param d the daemon handle
 * @param s the application-provided settings
 * @return #MHD_SC_OK on success,
 *         error code otherwise
 */
static MHD_FN_PAR_NONNULL_ALL_ MHD_FN_MUST_CHECK_RESULT_ enum MHD_StatusCode
check_app_tls_settings (struct MHD_Daemon *restrict d,
                        struct DaemonOptions *restrict s)
{
  mhd_assert (MHD_TLS_BACKEND_NONE != s->tls);
  mhd_assert ((MHD_TLS_BACKEND_GNUTLS == s->tls) \
              || (MHD_TLS_BACKEND_ANY == s->tls));
  if (NULL == s->tls_cert_key.v_mem_cert)
  {
    mhd_LOG_MSG (d, MHD_SC_TLS_CONF_BAD_CERT, \
                 "No valid TLS certificate is provided");
    return MHD_SC_TLS_CONF_BAD_CERT;
  }
  mhd_assert (NULL != s->tls_cert_key.v_mem_key);
#ifdef mhd_HAVE_TLS_ACME
  if (!mhd_tls_gnu_is_acme_alpn_supported (s)
      && s->acme_alpn_required)
  {
    mhd_LOG_MSG (d, MHD_SC_TLS_BACKEND_DAEMON_INCOMPATIBLE_SETTINGS,
                 "This build of GnuTLS backend does not support "
                 "ACME ALPN challenge protocol, but daemon settings "
                 "require it");
    return MHD_SC_TLS_BACKEND_DAEMON_INCOMPATIBLE_SETTINGS;
  }
#endif

  return MHD_SC_OK;
}


/* Sanity check: both macros cannot be defined at the same time */
#if defined(mhd_TLS_GNU_DH_PARAMS_USE_KNOWN) && \
  defined(mhd_TLS_GNU_DH_PARAMS_NEEDS_PKCS3)
#  error Invalid macro combination: both mhd_TLS_GNU_DH_PARAMS_USE_KNOWN and \
  mhd_TLS_GNU_DH_PARAMS_NEEDS_PKCS3 are defined
#endif

/**
 * Initialise daemon TLS Diffie-Hellman parameters.
 *
 * This function initialises Diffie-Hellman parameters for the daemon based
 * on GnuTLS recommended defaults.
 * With modern GnuTLS versions this function is a no-op and always succeeds.
 *
 * This function does not put any messages to the log.
 * @param d_tls the daemon TLS data
 * @return 'true' if succeeded,
 *         'false' if failed
 */
static MHD_FN_PAR_NONNULL_ALL_ MHD_FN_MUST_CHECK_RESULT_ bool
daemon_init_dh_data (struct mhd_TlsGnuDaemonData *restrict d_tls)
{
#if defined(mhd_TLS_GNU_DH_PARAMS_NEEDS_PKCS3)
  gnutls_datum_t dh_data;
  if (GNUTLS_E_SUCCESS  !=
      gnutls_dh_params_init (&(d_tls->dh_params)))
    return false;

  dh_data.data = mhd_DROP_CONST (mhd_tls_dh_params_pkcs3);
  dh_data.size = sizeof (mhd_tls_dh_params_pkcs3);
  if (GNUTLS_E_SUCCESS ==
      gnutls_dh_params_import_pkcs3 (d_tls->dh_params,
                                     &dh_data,
                                     GNUTLS_X509_FMT_PEM))
    return true; /* success exit point */

  /* Below is a clean-up code path */
  gnutls_dh_params_deinit (d_tls->dh_params);
  return false;
#else
  (void)d_tls;  /* Mute compiler warning */
  return true;
#endif
}


/**
 * De-initialise daemon TLS Diffie-Hellman parameters.
 * @param d_tls the daemon TLS data
 */
static MHD_FN_PAR_NONNULL_ALL_ void
daemon_deinit_dh_data (struct mhd_TlsGnuDaemonData *restrict d_tls)
{
#if defined(mhd_TLS_GNU_DH_PARAMS_NEEDS_PKCS3)
  mhd_assert (NULL != d_tls->dh_params);
  gnutls_dh_params_deinit (d_tls->dh_params);
#else
  (void)d_tls;  /* Mute compiler warning */
#endif
}


/**
 * Set credentials TLS Diffie-Hellman parameters.
 *
 * This function initialises Diffie-Hellman parameters based on GnuTLS
 * recommended defaults.
 * With modern GnuTLS versions this function is a no-op and always succeeds.
 *
 * This function does not put any messages to the log.
 * @param d_tls the daemon TLS data
 * @param cred the credentials TLS data
 * @return 'true' if succeeded,
 *         'false' if failed
 */
mhd_static_inline MHD_FN_PAR_NONNULL_ALL_ MHD_FN_MUST_CHECK_RESULT_ bool
tld_gnu_cred_set_dh_data (struct mhd_TlsGnuDaemonData *restrict d_tls,
                          struct mhd_TlsGnuCredData *restrict cred)
{
#if defined(mhd_TLS_GNU_DH_PARAMS_USE_KNOWN)
  (void)d_tls;  /* Mute compiler warning */
  /* Rely on reasonable TLS defaults set in the TLS library.
     Modern GnuTLS versions rely completely on RFC 7919 and do not need
     this function; therefore do not bother implementing special
     application-defined settings for security level just for a limited
     number of GnuTLS versions (>= 3.5.6 && < 3.6.0). */
  return (GNUTLS_E_SUCCESS ==
          gnutls_certificate_set_known_dh_params (cred->gnu_cred,
                                                  GNUTLS_SEC_PARAM_MEDIUM));
#elif defined(mhd_TLS_GNU_DH_PARAMS_NEEDS_PKCS3)
  gnutls_certificate_set_dh_params (cred->gnu_cred,
                                    d_tls->dh_params);
  return true; /* success exit point */
#else
  (void)cred;   /* Mute compiler warning */
  (void)d_tls;  /* Mute compiler warning */
  return true;
#endif
}


/**
 * Create TLS credentials from the provided certificate and key data
 *
 * @param d_tls the daemon TLS data
 * @param[out] cred the credentials data structure to be filled
 * @param with_ref_cnt whether to use the reference counter
 * @param cert_len the length of the @p cert buffer, not including the
 *                 zero-termination byte,
 *                 must not be zero
 * @param cert the certificate data in PEM format, zero-terminated
 * @param key_len the length of the @p key buffer, not including the
 *                zero-termination byte,
 *                must not be zero
 * @param key the private key data in PEM format, zero-terminated
 * @param pass the password for the private key, zero-terminated,
 *             may be NULL if the private key is not password-protected
 * @return #mhd_TLS_CRED_CREATE_OK on success,
 *         other enum mhd_TlsCredCreateResult values otherwise
 */
static MHD_FN_MUST_CHECK_RESULT_
MHD_FN_PAR_NONNULL_ (1) MHD_FN_PAR_NONNULL_ (2)
MHD_FN_PAR_NONNULL_ (5) MHD_FN_PAR_NONNULL_ (7)
MHD_FN_PAR_OUT_ (2)
MHD_FN_PAR_IN_SIZE_ (5, 4) MHD_FN_PAR_IN_SIZE_ (7, 6)
MHD_FN_PAR_CSTR_ (5) MHD_FN_PAR_CSTR_ (7) MHD_FN_PAR_CSTR_ (8)
enum mhd_TlsCredCreateResult
tls_gnu_cred_init (struct mhd_TlsGnuDaemonData *restrict d_tls,
                   struct mhd_TlsGnuCredData *restrict cred,
                   bool with_ref_cnt,
                   size_t cert_len,
                   const char *restrict cert,
                   size_t key_len,
                   const char *restrict key,
                   const char *restrict pass)
{
  enum mhd_TlsCredCreateResult ret;
  int res;
  gnutls_datum_t cert_data;
  gnutls_datum_t key_data;

  mhd_assert (0 != cert_len);
  mhd_assert (0 != key_len);

  if (mhd_COND_HARDLY_EVER (cert_len != (unsigned int)cert_len)
      || mhd_COND_HARDLY_EVER (key_len != (unsigned int)key_len))
    return mhd_TLS_CRED_CREATE_BAD_CRED_DATA;

  if (GNUTLS_E_SUCCESS !=
      gnutls_certificate_allocate_credentials (&(cred->gnu_cred)))
    return mhd_TLS_CRED_CREATE_ALLOC_FAILED;

  cert_data.data = (unsigned char *)mhd_DROP_CONST (cert);
  cert_data.size = (unsigned int)cert_len;
  key_data.data = (unsigned char *)mhd_DROP_CONST (key);
  key_data.size = (unsigned int)key_len;
  res = gnutls_certificate_set_x509_key_mem2 (cred->gnu_cred,
                                              &cert_data,
                                              &key_data,
                                              GNUTLS_X509_FMT_PEM,
                                              pass,
                                              0);

  switch (res)
  {
  case GNUTLS_E_SUCCESS:
    ret = mhd_TLS_CRED_CREATE_OK;
    break;
  case GNUTLS_E_MEMORY_ERROR:
    ret = mhd_TLS_CRED_CREATE_ALLOC_FAILED;
    break;
  default:
    ret = mhd_TLS_CRED_CREATE_BAD_CRED_DATA;
    break;
  }

  if (mhd_TLS_CRED_CREATE_OK == ret)
  {
    if (!tld_gnu_cred_set_dh_data (d_tls,
                                   cred))
      ret = mhd_TLS_CRED_CREATE_FAILED;

    if (mhd_TLS_CRED_CREATE_OK == ret)
    {
      if (with_ref_cnt)
      {
        if (!mhd_atomic_counter_init (&(cred->ref_cnt), 1u))
          ret = mhd_TLS_CRED_CREATE_ALLOC_FAILED; /* Not fully correct code path, but it is very unlikely to happen */
      }
#ifndef NDEBUG
      else
      {
        /* Initialise the reference counter to 0 for debug builds to catch
           any accidental use of the reference counter when it is not used. */
        if (!mhd_atomic_counter_init (&(cred->ref_cnt), 0u))
          ret = mhd_TLS_CRED_CREATE_ALLOC_FAILED; /* Not fully correct code path, but it is very unlikely to happen */
      }
#endif /* ! NDEBUG */

      if (mhd_TLS_CRED_CREATE_OK == ret)
        return ret; /* Success exit point */

      /* Below is a clean-up code path */
    }
  }

  gnutls_certificate_free_credentials (cred->gnu_cred);
  mhd_assert (mhd_TLS_CRED_CREATE_OK != ret);
  return ret; /* Failure exit point */
}


/**
 * Set certificate credentials for a GnuTLS session without acquiring a
 * reference.
 *
 * The GnuTLS session borrows the credentials.  The caller must keep @p cred
 * alive until the session is de-initialised or different certificate
 * credentials are set for the session.
 *
 * @param[in,out] c_tls the connection TLS data containing the session
 * @param cred the credentials to set
 * @return 'true' if the credentials were set successfully,
 *         'false' otherwise
 */
static MHD_FN_PAR_NONNULL_ALL_ MHD_FN_PAR_INOUT_ (1) bool
tls_gnu_cred_use_norefcnt (struct mhd_TlsGnuConnData *restrict c_tls,
                           const struct mhd_TlsGnuCredData *restrict cred)
{
  return (GNUTLS_E_SUCCESS ==
          gnutls_credentials_set (c_tls->sess,
                                  GNUTLS_CRD_CERTIFICATE,
                                  cred->gnu_cred));
}


#ifdef mhd_HAVE_GNUTLS_ACME
/**
 * Set certificate credentials for a GnuTLS session and acquire a reference.
 *
 * The reference counter is incremented only after GnuTLS accepts the
 * credentials.  The caller must release the acquired reference after the
 * session is de-initialised or the credentials are replaced in the session.
 *
 * @param[in,out] c_tls the connection TLS data containing the session
 * @param[in,out] cred the credentials to set and reference
 * @return 'true' if the credentials were set and referenced successfully,
 *         'false' otherwise
 */
static MHD_FN_PAR_NONNULL_ALL_ MHD_FN_PAR_INOUT_ (1) bool
tls_gnu_cred_use_refcnt (struct mhd_TlsGnuConnData *restrict c_tls,
                         struct mhd_TlsGnuCredData *restrict cred)
{
  bool res;

  res = tls_gnu_cred_use_norefcnt (c_tls,
                                   cred);
  if (res)
    mhd_atomic_counter_inc (&(cred->ref_cnt));

  return res;
}


#endif /* mhd_HAVE_GNUTLS_ACME */

/**
 * Decrement reference count and de-initialise TLS credentials if no
 * references left.
 * @param cred the credentials data structure to be deinitialised
 * @param with_ref_cnt whether to use the reference counter
 * @return 'true' if no references left and credentials de-initialised,
 *         'false' if there are still references left (never returned with
 *         @p with_ref_cnt set to 'false')
 */
static MHD_FN_PAR_NONNULL_ALL_ MHD_FN_PAR_INOUT_ (1) bool
tls_gnu_cred_deinit (struct mhd_TlsGnuCredData *restrict cred,
                     bool with_ref_cnt)
{
  mhd_assert (NULL != cred->gnu_cred);

  if (with_ref_cnt)
  {
    if (1u != mhd_atomic_counter_get_dec (&(cred->ref_cnt)))
      return false; /* Not the last reference, do not free credentials */
    mhd_atomic_counter_deinit (&(cred->ref_cnt));
  }
#ifndef NDEBUG
  else
  {
    mhd_assert (0u == mhd_atomic_counter_get (&(cred->ref_cnt)));
    mhd_atomic_counter_deinit (&(cred->ref_cnt));
  }
#endif /* ! NDEBUG */

  gnutls_certificate_free_credentials (cred->gnu_cred);
#ifndef NDEBUG
  cred->gnu_cred = NULL;
#endif /* ! NDEBUG */
  return true;
}


/**
 * Set daemon TLS credentials.
 * This function puts error messages to the log if needed.
 * @param d the daemon handle
 * @param d_tls the daemon TLS settings
 * @param s the application-provided settings
 * @return #MHD_SC_OK on success,
 *         error code otherwise
 */
static MHD_FN_PAR_NONNULL_ALL_ MHD_FN_MUST_CHECK_RESULT_ enum MHD_StatusCode
daemon_init_credentials (struct MHD_Daemon *restrict d,
                         struct mhd_TlsGnuDaemonData *restrict d_tls,
                         struct DaemonOptions *restrict s)
{
  size_t cert_len;
  size_t key_len;

  // TODO: Support multiple certificates
  cert_len = strlen (s->tls_cert_key.v_mem_cert); // TODO: Reuse calculated length
  key_len = strlen (s->tls_cert_key.v_mem_key);   // TODO: Reuse calculated length

  mhd_assert (0 != cert_len);
  mhd_assert (0 != key_len);

  switch (tls_gnu_cred_init (d_tls,
                             &(d_tls->cred),
                             false,
                             cert_len,
                             s->tls_cert_key.v_mem_cert,
                             key_len,
                             s->tls_cert_key.v_mem_key,
                             s->tls_cert_key.v_mem_pass))
  {
  case mhd_TLS_CRED_CREATE_OK:
    break;

  case mhd_TLS_CRED_CREATE_BAD_CRED_DATA:
    mhd_LOG_MSG (d, MHD_SC_TLS_CONF_BAD_CERT,
                 "Failed to set the provided TLS certificate");
    return MHD_SC_TLS_CONF_BAD_CERT;

  case mhd_TLS_CRED_CREATE_ALLOC_FAILED:
    mhd_LOG_MSG (d, MHD_SC_DAEMON_MEM_ALLOC_FAILURE,
                 "Failed to allocate memory or other resources "
                 "for TLS credentials");
    return MHD_SC_DAEMON_MEM_ALLOC_FAILURE;

  case mhd_TLS_CRED_CREATE_FAILED:
  case mhd_TLS_CRED_CREATE_UNSUPPORTED:
    mhd_LOG_MSG (d, MHD_SC_TLS_DAEMON_INIT_FAILED,
                 "Failed to initialise TLS credentials for the daemon");
    return MHD_SC_TLS_DAEMON_INIT_FAILED;
  default:
    mhd_UNREACHABLE ();
    return MHD_SC_INTERNAL_ERROR;
  }

  return MHD_SC_OK;
}


/**
 * Free daemon fully allocated credentials.
 * @param d_tls the daemon TLS settings
 */
static MHD_FN_PAR_NONNULL_ALL_ void
daemon_deinit_credentials (struct mhd_TlsGnuDaemonData *restrict d_tls)
{
  mhd_assert (NULL != d_tls->cred.gnu_cred);
  /* To avoid dangling pointer to DH data in the credentials,
     free credentials first and then free DH data. */
  (void)tls_gnu_cred_deinit (&(d_tls->cred),
                             false);
}


/**
 * Try to set specified GnuTLS priorities string
 * @param prio_string the priorities string
 * @param d_tls the daemon TLS settings
 * @return GNUTLS_E_SUCCESS on success,
 *         GnuTLS error code otherwise
 */
static MHD_FN_PAR_CSTR_ (1) MHD_FN_PAR_NONNULL_ (2) MHD_FN_PAR_INOUT_ (2) int
try_prio_string (const char *restrict prio_string,
                 struct mhd_TlsGnuDaemonData *restrict d_tls)
{
  int res;
  mhd_DBG_PRINT_TLS_INFO_PARAM1 ("Trying '%s' priorities",
                                 prio_string ? prio_string : "[NULL]");

  res = gnutls_priority_init (&(d_tls->pri_cache),
                              prio_string,
                              NULL);

  if (GNUTLS_E_SUCCESS == res)
  {
    mhd_DBG_PRINT_TLS_INFO_PARAM1 ("Initialised with '%s' priorities",
                                   prio_string ? prio_string : "[NULL]");
    return res;
  }

  mhd_DBG_PRINT_TLS_INFO_PARAM1 ("Failed initialise priorities: %s",
                                 gnutls_strerror (res));

  return res;
}


static const struct MHD_StringNullable tlsgnulib_base_priorities[] = {
  /* Do not use "multi-keyword": if the first configuration is found, but has
     some error, the next configuration is not tried. */
#if 0 /* ifdef mhd_TLS_GNU_SUPPORTS_MULTI_KEYWORDS_PRIORITY */
  mhd_MSTR_INIT ("@LIBMICROHTTPD,SYSTEM")
#else
  mhd_MSTR_INIT ("@LIBMICROHTTPD")
  ,
  mhd_MSTR_INIT ("@SYSTEM")
#endif
  ,
  {0, NULL}
  ,
  mhd_MSTR_INIT ("NORMAL")
};

/**
 * Initialise GnuTLS priorities cache
 * @param d the daemon handle
 * @param d_tls the daemon TLS settings
 * @param s the application-provided settings
 * @return #MHD_SC_OK on success,
 *         error code otherwise
 */
static MHD_FN_PAR_NONNULL_ALL_ MHD_FN_MUST_CHECK_RESULT_ enum MHD_StatusCode
daemon_init_priorities_cache (struct MHD_Daemon *restrict d,
                              struct mhd_TlsGnuDaemonData *restrict d_tls,
                              struct DaemonOptions *restrict s)
{
  size_t i;

  if (NULL != s->tls_app_name.v_app_name)
  {
    char app_name_uc[128u + 1u] = { '@' };
    const size_t app_name_len = strlen (s->tls_app_name.v_app_name);
    int res;

    mhd_ASSUME (128u > app_name_len);

    mhd_str_to_uppercase_bin_n (app_name_len + 1u, /* '+1' for zero-termination */
                                s->tls_app_name.v_app_name,
                                app_name_uc + 1u);

    res = try_prio_string (app_name_uc,
                           d_tls);
    if (GNUTLS_E_SUCCESS == res)
      return MHD_SC_OK;
    else if (GNUTLS_E_MEMORY_ERROR == res)
      return MHD_SC_DAEMON_MEM_ALLOC_FAILURE;

    mhd_LOG_PRINT (d, \
                   s->tls_app_name.v_disable_fallback ?
                   MHD_SC_TLS_DAEMON_INIT_FAILED :
                   MHD_SC_TLS_LIB_CONF_WARNING, \
                   mhd_LOG_FMT ("Failed to initialise '%s' priorities"),
                   gnutls_strerror (res));

    if (s->tls_app_name.v_disable_fallback)
      return MHD_SC_TLS_DAEMON_INIT_FAILED;
  }

  for (i = 0; i < mhd_ARR_NUM_ELEMS (tlsgnulib_base_priorities); ++i)
  {
    int res;
#if !defined(mhd_TLS_GNU_TREATS_NULL_AS_DEF_PRIORITY)
    if (NULL == tlsgnulib_base_priorities[i].cstr)
    {
      /* GnuTLS default priorities */
#  if defined(mhd_TLS_GNU_NULL_PRIO_CACHE_MEANS_DEF_PRIORITY)
      d_tls->pri_cache = NULL;
      mhd_DBG_PRINT_TLS_INFO_MSG ("Using NULL pointer as default "
                                  "GnuTLS priorities");
      return MHD_SC_OK;
#  else
      continue; /* "default" priorities cannot be used */
#  endif
    }
#endif /* ! mhd_TLS_GNU_TREATS_NULL_AS_DEF_PRIORITY */
    res = try_prio_string (tlsgnulib_base_priorities[i].cstr,
                           d_tls);

    if (GNUTLS_E_SUCCESS == res)
      return MHD_SC_OK;
    else if (GNUTLS_E_MEMORY_ERROR == res)
      return MHD_SC_DAEMON_MEM_ALLOC_FAILURE;
  }

  mhd_LOG_MSG (d, MHD_SC_TLS_DAEMON_INIT_FAILED, \
               "Failed to initialise TLS priorities cache");
  return MHD_SC_TLS_DAEMON_INIT_FAILED;
}


/**
 * De-initialise priorities cache
 * @param d_tls the daemon TLS settings
 */
static MHD_FN_PAR_NONNULL_ALL_ void
daemon_deinit_priorities_cache (struct mhd_TlsGnuDaemonData *restrict d_tls)
{
#if !defined(mhd_TLS_GNU_NULL_PRIO_CACHE_MEANS_DEF_PRIORITY)
  mhd_assert (NULL != d_tls->pri_cache);
#else
  if (NULL != d_tls->pri_cache)
#endif
  gnutls_priority_deinit (d_tls->pri_cache);
}


MHD_INTERNAL MHD_FN_MUST_CHECK_RESULT_ MHD_FN_PAR_NONNULL_ALL_
MHD_FN_PAR_OUT_ (3) mhd_StatusCodeInt
mhd_tls_gnu_daemon_init3 (struct MHD_Daemon *restrict d,
                          struct DaemonOptions *restrict s,
                          struct mhd_TlsGnuDaemonData **restrict p_d_tls)
{
  mhd_StatusCodeInt res;
  struct mhd_TlsGnuDaemonData *restrict d_tls;

  /* Successful initialisation must be checked earlier */
  mhd_assert (gnutls_lib_inited);

  res = check_app_tls_settings (d, s);
  if (MHD_SC_OK != res)
    return res;

  d_tls = (struct mhd_TlsGnuDaemonData *)
          mhd_calloc (1, sizeof (struct mhd_TlsGnuDaemonData));
  *p_d_tls = d_tls;
  if (NULL == d_tls)
    return MHD_SC_DAEMON_MEM_ALLOC_FAILURE;

#ifndef HAVE_NULL_PTR_ALL_ZEROS
#  ifdef mhd_TLS_GNU_DH_PARAMS_NEEDS_PKCS3
  d_tls->dh_params = NULL;
#  endif /* mhd_TLS_GNU_DH_PARAMS_NEEDS_PKCS3 */
#  ifdef mhd_HAVE_GNUTLS_ACME
  d_tls->acme_certs = NULL;
#  endif /* mhd_HAVE_GNUTLS_ACME */
  d_tls->cred.gnu_cred = NULL;
  d_tls->pri_cache = NULL;
#  ifdef mhd_TLS_GNU_HAS_ALPN
  d_tls->alpn_prots[0].data = NULL;
  d_tls->alpn_prots[1].data = NULL;
  d_tls->alpn_prots[2].data = NULL;
#  endif /* mhd_TLS_GNU_HAS_ALPN */
#endif /* ! HAVE_NULL_PTR_ALL_ZEROS */

#ifdef mhd_HAVE_GNUTLS_ACME
  d_tls->acme_certs = mhd_daemon_get_acme_certs (d);
#endif /* mhd_HAVE_GNUTLS_ACME */

#ifdef mhd_TLS_GNU_HAS_ALPN
  // TODO: use daemon option to disable ALPN
  // TODO: use daemon option to select protocols for ALPN
  d_tls->num_alpn_prots = 0;

#  ifdef MHD_SUPPORT_HTTP2
  if (1 /* enabled HTTP/2 ? */)
    d_tls->alpn_prots[d_tls->num_alpn_prots++] = mhd_alpn_dat_http2;
#  endif /* MHD_SUPPORT_HTTP2 */

  if (1 /* enabled HTTP/1.x ? */)
  {
    d_tls->alpn_prots[d_tls->num_alpn_prots++] = mhd_alpn_dat_http1_1;
    d_tls->alpn_prots[d_tls->num_alpn_prots++] = mhd_alpn_dat_http1_0;
  }

  mhd_assert (mhd_ARR_NUM_ELEMS (d_tls->alpn_prots) >= d_tls->num_alpn_prots);
#endif /* mhd_TLS_GNU_HAS_ALPN */

  if (!daemon_init_dh_data (d_tls))
  {
    mhd_LOG_MSG (d, MHD_SC_TLS_DAEMON_INIT_FAILED, \
                 "Failed to initialise Diffie-Hellman parameters " \
                 "for the daemon");
    res = MHD_SC_TLS_DAEMON_INIT_FAILED;
  }
  else
  {
    res = daemon_init_credentials (d,
                                   d_tls,
                                   s);
    if (MHD_SC_OK == res)
    {
      res = daemon_init_priorities_cache (d,
                                          d_tls,
                                          s);
      if (MHD_SC_OK == res)
        return MHD_SC_OK; /* Success exit point */

      /* Below is a clean-up code path */
      daemon_deinit_credentials (d_tls);
    }
    daemon_deinit_dh_data (d_tls);
  }

  free (d_tls);
  *p_d_tls = NULL;
  mhd_assert (MHD_SC_OK != res);
  return res;
}


MHD_INTERNAL MHD_FN_PAR_NONNULL_ALL_
MHD_FN_PAR_INOUT_ (1) void
mhd_tls_gnu_daemon_deinit (struct mhd_TlsGnuDaemonData *restrict d_tls)
{
  mhd_assert (NULL != d_tls);
  daemon_deinit_priorities_cache (d_tls);
  daemon_deinit_credentials (d_tls);
  daemon_deinit_dh_data (d_tls);
  free (d_tls);
}


/* ** Credentials creation / destruction ** */

#ifdef mhd_HAVE_GNUTLS_ACME

MHD_INTERNAL MHD_FN_MUST_CHECK_RESULT_
MHD_FN_PAR_NONNULL_ (1) MHD_FN_PAR_NONNULL_ (2)
MHD_FN_PAR_NONNULL_ (4) MHD_FN_PAR_NONNULL_ (6)
MHD_FN_PAR_OUT_ (2)
MHD_FN_PAR_IN_SIZE_ (4, 3) MHD_FN_PAR_IN_SIZE_ (6, 5)
MHD_FN_PAR_CSTR_ (4) MHD_FN_PAR_CSTR_ (6) MHD_FN_PAR_CSTR_ (7)
enum mhd_TlsCredCreateResult
mhd_tls_gnu_cred_create_nopl (struct mhd_TlsGnuDaemonData *restrict d_tls,
                              union mhd_TlsCredDataPtr *restrict pp_cred,
                              size_t cert_len,
                              const char *restrict cert,
                              size_t key_len,
                              const char *restrict key,
                              const char *restrict pass)
{
  enum mhd_TlsCredCreateResult res;

  pp_cred->gnu = (struct mhd_TlsGnuCredData *)
                 mhd_calloc (1,
                             sizeof(struct mhd_TlsGnuCredData));
  if (NULL == pp_cred->gnu)
    return mhd_TLS_CRED_CREATE_ALLOC_FAILED;

  res = tls_gnu_cred_init (d_tls,
                           pp_cred->gnu,
                           true,
                           cert_len,
                           cert,
                           key_len,
                           key,
                           pass);
  if (mhd_TLS_CRED_CREATE_OK == res)
    return res; /* Success exit point */

  free (pp_cred->gnu);
  pp_cred->gnu = NULL;
  mhd_assert (mhd_TLS_CRED_CREATE_OK != res);
  return res; /* Failure exit point */
}


MHD_INTERNAL void
mhd_tls_gnu_cred_destroy_nodmn (union mhd_TlsCredDataPtr cred)
{
  mhd_ASSUME (NULL != cred.gnu);
  if (tls_gnu_cred_deinit (cred.gnu,
                           true))
    free (cred.gnu);
}


#endif /* mhd_HAVE_GNUTLS_ACME */


/* ** Connection initialisation / de-initialisation ** */

MHD_INTERNAL size_t
mhd_tls_gnu_conn_get_tls_size_v (void)
{
  return sizeof (struct mhd_TlsGnuConnData);
}


#ifdef mhd_TLS_GNU_HAS_ALPN
/**
 * Set the configured ALPN protocols for a GnuTLS session.
 *
 * @param d_tls the daemon TLS settings containing the configured protocols
 * @param[in,out] c_tls the connection TLS data containing the session
 * @return 'true' if no protocols are configured or the protocols were set
 *         successfully,
 *         'false' otherwise
 */
static MHD_FN_PAR_NONNULL_ALL_ bool
conn_set_configured_alpn (const struct mhd_TlsGnuDaemonData *restrict d_tls,
                          struct mhd_TlsGnuConnData *restrict c_tls)
{
  unsigned int alpn_flags;

  if (0u == d_tls->num_alpn_prots)
    return true; /* Nothing to set */


  alpn_flags = 0;
#  if 0
  alpn_flags |= GNUTLS_ALPN_SERVER_PRECEDENCE;
#  endif

  return (GNUTLS_E_SUCCESS ==
          gnutls_alpn_set_protocols (c_tls->sess,
                                     d_tls->alpn_prots,
                                     d_tls->num_alpn_prots,
                                     alpn_flags));
}


#endif /* mhd_TLS_GNU_HAS_ALPN */


#ifdef mhd_HAVE_GNUTLS_ACME

#  ifdef mhd_USE_GNUTLS_EXT_RAW_PARSE
/**
 * Check one ClientHello extension reported by the GnuTLS raw extension parser.
 *
 * @param[in,out] cls the incremental ACME ClientHello check state
 * @param tls_id the TLS extension identifier
 * @param data the complete extension data
 * @param data_size the size of @p data in bytes
 * @return #GNUTLS_E_SUCCESS if checking should continue,
 *         #GNUTLS_E_ILLEGAL_PARAMETER if checking should stop
 */
static int
mhd_tls_gnu_acme_check_cb (void *cls,
                           unsigned int tls_id,
                           const unsigned char *data,
                           unsigned int data_size)
{
  struct mhd_TlsClientHelloAcmeCheckData *const restrict check
    = (struct mhd_TlsClientHelloAcmeCheckData *)cls;
  size_t data_size_t = (size_t)data_size;

  if (data_size != data_size_t)
    return GNUTLS_E_ILLEGAL_PARAMETER; /* The extension is too large, reject */

  if (!mhd_tls_acme_check_ext (tls_id,
                               data_size_t,
                               data,
                               check))
    return GNUTLS_E_ILLEGAL_PARAMETER; /* Any negative number stops processing */

  return GNUTLS_E_SUCCESS;
}


#  endif /* mhd_USE_GNUTLS_EXT_RAW_PARSE */

/**
 * GnuTLS handshake hook for checking a ClientHello message for ACME ALPN.
 *
 * @param[in,out] sess the GnuTLS session processing the ClientHello message
 * @param htype the type of the handshake message being processed,
 *              one of the @a gnutls_handshake_description_t values
 * @param when set to non-zero called during post-processing or generation,
 *             and to zero otherwise
 * @param incoming set to non-zero if processing incoming message and
 *                 to zero if processing an outgoing message
 * @param msg the content of the handshake message without the handshake
 *            headers
 * @return #GNUTLS_E_SUCCESS for a normal HTTPS ClientHello or after successful
 *         ACME setup,
 *         a negative GnuTLS error code to abort the handshake otherwise
 */
static int
mhd_tls_gnu_hello_hook_acme (gnutls_session_t sess,
                             unsigned int htype,
                             unsigned when,
                             unsigned int incoming,
                             const gnutls_datum_t *msg)
{
  struct mhd_TlsGnuConnData *const restrict c_tls =
    (struct mhd_TlsGnuConnData *)gnutls_session_get_ptr (sess);
  const union mhd_TlsCredDataPtr *acme_cred; /* Set to non-NULL if request is recognised ACME challenge */
  union mhd_TlsCredDataPtr replaced_cred; /* Set to non-NULL if the ACME credentials are replaced */
  bool acme_ok;  /* Used special response for ACME challenge  */

  mhd_assert (GNUTLS_HANDSHAKE_CLIENT_HELLO == htype);
  mhd_assert (GNUTLS_HOOK_PRE == when);
  mhd_assert (incoming);
  mhd_assert (NULL != c_tls);
  mhd_assert (NULL != c_tls->d_tls);
  mhd_assert (c_tls->sess == sess);

#  ifdef NDEBUG
  (void)htype;
  (void)when;
  (void)incoming;
#  endif /* NDEBUG */

#  ifdef mhd_USE_GNUTLS_EXT_RAW_PARSE
  if (1)
  {
    bool parse_ok;
    struct mhd_TlsClientHelloAcmeCheckData acme_check;

    mhd_tls_acme_check_ext_init (&acme_check,
                                 c_tls->d_tls->acme_certs);

    parse_ok = (GNUTLS_E_SUCCESS ==
                gnutls_ext_raw_parse (&acme_check,
                                      &mhd_tls_gnu_acme_check_cb,
                                      msg,
                                      GNUTLS_EXT_RAW_FLAG_TLS_CLIENT_HELLO));

    acme_cred = mhd_tls_acme_check_ext_finish (&acme_check,
                                               parse_ok);
  }
#  else  /* ! mhd_USE_GNUTLS_EXT_RAW_PARSE */
  if (1)
  {
    size_t msg_size = (size_t)msg->size;

    if (msg_size != msg->size)
      return GNUTLS_E_ILLEGAL_PARAMETER; /* The message is too large, reject */

    acme_cred =
      mhd_tls_acme_check_clienthello_body (msg_size,
                                           msg->data,
                                           c_tls->d_tls->acme_certs);
  }
#  endif /* ! mhd_USE_GNUTLS_EXT_RAW_PARSE */

  if (NULL == acme_cred)
  {
    /* Normal (not ACME ALPN challenge) connection */
    if (NULL != c_tls->acme_cred.gnu) /* Second ClientHello after TLS 1.3 HRR with another result */
    {
      mhd_assert (c_tls->clienthello_processed);
      return GNUTLS_E_UNEXPECTED_HANDSHAKE_PACKET; /* Unmatched ClientHello, abort handshake */
    }

    /* Process the connection as a normal HTTPS connection */
    if (!c_tls->clienthello_processed)
      (void)conn_set_configured_alpn (c_tls->d_tls,   /* Function cannot be called twice for the same connection */
                                      c_tls);

    c_tls->clienthello_processed = true;
    return GNUTLS_E_SUCCESS; /* Non-ACME connection exit point */
  }

  /* Process the connection as an ACME ALPN challenge connection */

  mhd_assert (NULL != acme_cred->gnu);

  acme_ok = true; /* Assume success unless something fails below */
  if (c_tls->clienthello_processed)
    acme_ok = (NULL != c_tls->acme_cred.gnu);  /* The first ClientHello was processed as an ACME connection too */

  replaced_cred.gnu = NULL;
  if (acme_ok)
  {
    if ((NULL != c_tls->acme_cred.gnu)
        && (acme_cred->gnu != c_tls->acme_cred.gnu))
    { /* The list of ACME credentials has changed since the last ClientHello, release the old credentials */
      replaced_cred = c_tls->acme_cred;
      c_tls->acme_cred.gnu = NULL;
    }

    if (NULL == c_tls->acme_cred.gnu)
    {
      acme_ok = tls_gnu_cred_use_refcnt (c_tls,
                                         acme_cred->gnu);
      if (acme_ok)
        c_tls->acme_cred = *acme_cred;
    }
  }
  /* If non-NULL was returned, the daemon's certificates list must be
     unlocked */
  mhd_daemon_acme_cert_r_unlock (c_tls->d_tls->acme_certs);

  /* Release old credentials if any */
  if (NULL != replaced_cred.gnu)
    mhd_tls_gnu_cred_destroy_nodmn (replaced_cred);

  if (acme_ok)
  {
    /* Handle ALPN */
    if (!c_tls->clienthello_processed)
      acme_ok = (GNUTLS_E_SUCCESS ==
                 gnutls_alpn_set_protocols (c_tls->sess,   /* Function cannot be called twice for the same connection */
                                            &mhd_alpn_dat_acme,
                                            1u,
                                            GNUTLS_ALPN_MANDATORY));
  }

  c_tls->clienthello_processed = true;
  return acme_ok ?
         GNUTLS_E_SUCCESS
         : GNUTLS_E_INTERNAL_ERROR; /* Any negative number stops processing */
}


#endif /* mhd_HAVE_GNUTLS_ACME */

MHD_INTERNAL MHD_FN_MUST_CHECK_RESULT_ MHD_FN_PAR_NONNULL_ALL_
MHD_FN_PAR_OUT_ (3) bool
mhd_tls_gnu_conn_init (const struct mhd_TlsGnuDaemonData *restrict d_tls,
                       const struct mhd_ConnSocket *sk,
                       struct mhd_TlsGnuConnData *restrict c_tls)
{
  unsigned int c_flags;
  int res;

  c_flags = GNUTLS_SERVER;
#if GNUTLS_VERSION_NUMBER >= 0x030000
  /* Note: the proper support for the blocking sockets may require use of
     gnutls_handshake_set_timeout() and
     gnutls_transport_set_pull_timeout_function() (the latter is not actually
     required for the modern GnuTLS versions at least) */
  if (sk->props.is_nonblck)
    c_flags |= GNUTLS_NONBLOCK;
#endif
#ifdef mhd_TLS_GNU_HAS_NO_SIGNAL
  c_flags |= GNUTLS_NO_SIGNAL;
#endif

  if (GNUTLS_E_SUCCESS !=
      gnutls_init (&(c_tls->sess),
                   c_flags))
    return false;

#if GNUTLS_VERSION_NUMBER >= 0x030100
  if (!sk->props.is_nonblck)
    gnutls_handshake_set_timeout (c_tls->sess,
                                  GNUTLS_DEFAULT_HANDSHAKE_TIMEOUT);
#endif
#if !defined(mhd_TLS_GNU_NULL_PRIO_CACHE_MEANS_DEF_PRIORITY)
  mhd_assert (NULL != d_tls->pri_cache);
#else
  if (NULL == d_tls->pri_cache)
    res = gnutls_set_default_priority (c_tls->sess);
  else
#endif
  res = gnutls_priority_set (c_tls->sess,
                             d_tls->pri_cache);

  if (GNUTLS_E_SUCCESS == res)
  {
    if (tls_gnu_cred_use_norefcnt (c_tls,
                                   &(d_tls->cred)))
    {
#if defined(mhd_TLS_GNU_HAS_TRANSP_SET_INT) && defined(MHD_SOCKETS_KIND_POSIX)
      gnutls_transport_set_int (c_tls->sess,
                                sk->fd);
#elif defined(MHD_SOCKETS_KIND_POSIX)
      gnutls_transport_set_ptr (c_tls->sess,
                                mhd_INT_TO_PTR (sk->fd));
#else  /* MHD_SOCKETS_KIND_WINSOCK */
      gnutls_transport_set_ptr (c_tls->sess,
                                mhd_UINT_TO_PTR (sk->fd));
#endif /* MHD_SOCKETS_KIND_WINSOCK */

      /* The basic TLS session properties has been set.
         The rest is optional settings. */

#if defined(mhd_HAVE_GNUTLS_ACME)
#  ifndef HAVE_NULL_PTR_ALL_ZEROS
      c_tls->acme_cred.gnu = NULL;
      c_tls->d_tls = NULL;
#  endif /* HAVE_NULL_PTR_ALL_ZEROS */
      if (mhd_daemon_has_acme_certs (d_tls->acme_certs))
      {
        c_tls->d_tls = d_tls;
        gnutls_session_set_ptr (c_tls->sess,
                                c_tls);
        gnutls_handshake_set_hook_function (c_tls->sess,
                                            GNUTLS_HANDSHAKE_CLIENT_HELLO,
                                            GNUTLS_HOOK_PRE,
                                            &mhd_tls_gnu_hello_hook_acme);
        /* Do not set ALPN here as ALPN selection depends on whether
           connection is processed as HTTPS connection or as ACME ALPN
           challenge connection. */
      }
      else
#endif /* mhd_HAVE_GNUTLS_ACME */
#ifdef mhd_TLS_GNU_HAS_ALPN
      (void)conn_set_configured_alpn (d_tls,
                                      c_tls);  /* Ignore result */
#endif /* mhd_TLS_GNU_HAS_ALPN */

#ifndef NDEBUG
      c_tls->dbg.is_inited = true;
#endif /* ! NDEBUG */

      return true; /* Success exit point */
    }
    /* Below is a clean-up code path */
  }

  gnutls_deinit (c_tls->sess);
  return false; /* Failure exit point */
}


/**
 * De-initialise connection TLS settings.
 * The provided pointer is not freed/deallocated.
 * @param c_tls the initialised connection TLS settings
 */
MHD_INTERNAL MHD_FN_PAR_NONNULL_ALL_ void
mhd_tls_gnu_conn_deinit (struct mhd_TlsGnuConnData *restrict c_tls)
{
  mhd_assert (NULL != c_tls->sess);
  mhd_assert (c_tls->dbg.is_inited);
  gnutls_deinit (c_tls->sess);
#ifdef mhd_HAVE_GNUTLS_ACME
  if (NULL != c_tls->acme_cred.gnu)
    mhd_tls_gnu_cred_destroy_nodmn (c_tls->acme_cred);
#endif /* mhd_HAVE_GNUTLS_ACME */
}


/* ** TLS connection establishing ** */

MHD_INTERNAL MHD_FN_MUST_CHECK_RESULT_ MHD_FN_PAR_NONNULL_ALL_
enum mhd_TlsProcedureResult
mhd_tls_gnu_conn_handshake (struct mhd_TlsGnuConnData *restrict c_tls)
{
  int res;

  mhd_assert (c_tls->dbg.is_inited);
  mhd_assert (!c_tls->dbg.is_tls_handshake_completed);
  mhd_assert (!c_tls->dbg.is_finished);
  mhd_assert (!c_tls->dbg.is_failed);

  res = gnutls_handshake (c_tls->sess);
  switch (res)
  {
  case GNUTLS_E_SUCCESS:
#ifndef NDEBUG
    c_tls->dbg.is_tls_handshake_completed = true;
#endif /* ! NDEBUG */
    return mhd_TLS_PROCED_SUCCESS;
  case GNUTLS_E_INTERRUPTED:
  case GNUTLS_E_AGAIN:
  case GNUTLS_E_WARNING_ALERT_RECEIVED: /* Ignore any warning for now */
    if (1)
    {
      int is_sending;

      is_sending = gnutls_record_get_direction (c_tls->sess);
      if (GNUTLS_E_INTERRUPTED == res)
        return is_sending ?
               mhd_TLS_PROCED_SEND_INTERRUPTED :
               mhd_TLS_PROCED_RECV_INTERRUPTED;
      return is_sending ?
             mhd_TLS_PROCED_SEND_MORE_NEEDED :
             mhd_TLS_PROCED_RECV_MORE_NEEDED;
    }
    break;
  default:
    break;
  }
#ifndef NDEBUG
  c_tls->dbg.is_failed = true;
#endif /* ! NDEBUG */
  return mhd_TLS_PROCED_FAILED;
}


MHD_INTERNAL MHD_FN_MUST_CHECK_RESULT_ MHD_FN_PAR_NONNULL_ALL_
enum mhd_TlsProcedureResult
mhd_tls_gnu_conn_shutdown (struct mhd_TlsGnuConnData *restrict c_tls)
{
  int res;

  mhd_assert (c_tls->dbg.is_inited);
  mhd_assert (c_tls->dbg.is_tls_handshake_completed);
  mhd_assert (!c_tls->dbg.is_finished);
  mhd_assert (!c_tls->dbg.is_failed);

  res = gnutls_bye (c_tls->sess,
                    c_tls->rmt_shut_tls_wr ? GNUTLS_SHUT_WR : GNUTLS_SHUT_RDWR);
  switch (res)
  {
  case GNUTLS_E_SUCCESS:
#ifndef NDEBUG
    c_tls->dbg.is_finished = true;
#endif /* ! NDEBUG */
    return mhd_TLS_PROCED_SUCCESS;
  case GNUTLS_E_INTERRUPTED:
  case GNUTLS_E_AGAIN:
  case GNUTLS_E_WARNING_ALERT_RECEIVED: /* Ignore any warning for now */
    if (1)
    {
      int is_sending;

      is_sending = gnutls_record_get_direction (c_tls->sess);
      if (GNUTLS_E_INTERRUPTED == res)
        return is_sending ?
               mhd_TLS_PROCED_SEND_INTERRUPTED :
               mhd_TLS_PROCED_RECV_INTERRUPTED;
      return is_sending ?
             mhd_TLS_PROCED_SEND_MORE_NEEDED :
             mhd_TLS_PROCED_RECV_MORE_NEEDED;
    }
    break;
  default:
    break;
  }
#ifndef NDEBUG
  c_tls->dbg.is_failed = true;
#endif /* ! NDEBUG */
  return mhd_TLS_PROCED_FAILED;
}


/* ** Data receiving and sending ** */

MHD_INTERNAL MHD_FN_PAR_NONNULL_ALL_
MHD_FN_PAR_OUT_SIZE_ (3, 2)
MHD_FN_PAR_OUT_ (4) enum mhd_SocketError
mhd_tls_gnu_conn_recv (struct mhd_TlsGnuConnData *restrict c_tls,
                       size_t buf_size,
                       char buf[MHD_FN_PAR_DYN_ARR_SIZE_ (buf_size)],
                       size_t *restrict received)
{
  ssize_t res;

  mhd_assert (c_tls->dbg.is_inited);
  mhd_assert (c_tls->dbg.is_tls_handshake_completed);
  mhd_assert (!c_tls->dbg.is_finished);
  mhd_assert (!c_tls->dbg.is_failed);
#ifdef mhd_HAVE_GNUTLS_ACME
  mhd_assert (NULL == c_tls->acme_cred.gnu);
#endif /* mhd_HAVE_GNUTLS_ACME */

  /* Check for GnuTLS return value limitation */
  if (0 > (ssize_t)buf_size)
    buf_size = (ssize_t)((~((size_t)0u)) >> 1);   /* SSIZE_MAX */

  res = gnutls_record_recv (c_tls->sess,
                            buf,
                            buf_size);
  if (0 >= res)
  {
    *received = 0;
    switch (res)
    {
    case 0: /* Not an error */
      c_tls->rmt_shut_tls_wr = true;
      return mhd_SOCKET_ERR_NO_ERROR;
    case GNUTLS_E_AGAIN:
      return mhd_SOCKET_ERR_AGAIN;
    case GNUTLS_E_INTERRUPTED:
      return mhd_SOCKET_ERR_INTR;
    case GNUTLS_E_PREMATURE_TERMINATION:
      return mhd_SOCKET_ERR_CONNRESET;
    default:
      break;
    }
    /* Treat all other kinds of errors as hard errors */
#ifndef NDEBUG
    c_tls->dbg.is_failed = true;
#endif /* ! NDEBUG */
    return mhd_SOCKET_ERR_TLS;
  }

  *received = (size_t)res;
  return mhd_SOCKET_ERR_NO_ERROR;
}


MHD_INTERNAL MHD_FN_PAR_NONNULL_ALL_ bool
mhd_tls_gnu_conn_has_data_in (struct mhd_TlsGnuConnData *restrict c_tls)
{
  return 0 != gnutls_record_check_pending (c_tls->sess);
}


MHD_INTERNAL MHD_FN_PAR_NONNULL_ALL_
MHD_FN_PAR_IN_SIZE_ (3, 2)
MHD_FN_PAR_OUT_ (4) enum mhd_SocketError
mhd_tls_gnu_conn_send4 (struct mhd_TlsGnuConnData *restrict c_tls,
                        size_t buf_size,
                        const char buf[MHD_FN_PAR_DYN_ARR_SIZE_ (buf_size)],
                        size_t *restrict sent)
{
  ssize_t res;

  mhd_assert (c_tls->dbg.is_inited);
  mhd_assert (c_tls->dbg.is_tls_handshake_completed);
  mhd_assert (!c_tls->dbg.is_finished);
  mhd_assert (!c_tls->dbg.is_failed);
#ifdef mhd_HAVE_GNUTLS_ACME
  mhd_assert (NULL == c_tls->acme_cred.gnu);
#endif /* mhd_HAVE_GNUTLS_ACME */

  /* Check for GnuTLS return value limitation */
  if (0 > (ssize_t)buf_size)
    buf_size = (ssize_t)((~((size_t)0u)) >> 1);   /* SSIZE_MAX */

  res = gnutls_record_send (c_tls->sess,
                            buf,
                            buf_size);

  mhd_assert (0 != res);

  if (0 > res)
  {
    *sent = 0;
    switch (res)
    {
    case GNUTLS_E_AGAIN:
      return mhd_SOCKET_ERR_AGAIN;
    case GNUTLS_E_INTERRUPTED:
      return mhd_SOCKET_ERR_INTR;
    case GNUTLS_E_PREMATURE_TERMINATION:
      return mhd_SOCKET_ERR_CONNRESET;
    default:
      break;
    }
    /* Treat all other kinds of errors as hard errors */
#ifndef NDEBUG
    c_tls->dbg.is_failed = true;
#endif /* ! NDEBUG */
    return mhd_SOCKET_ERR_TLS;
  }

  *sent = (size_t)res;
  return mhd_SOCKET_ERR_NO_ERROR;
}


/* ** TLS connection information ** */

MHD_INTERNAL MHD_FN_PAR_NONNULL_ALL_
MHD_FN_PAR_OUT_ (2) void
mhd_tls_gnu_conn_get_tls_sess (
  struct mhd_TlsGnuConnData *restrict c_tls,
  union MHD_ConnInfoDynamicTlsSess *restrict tls_sess_out)
{
  tls_sess_out->v_gnutls_session = c_tls->sess;
}


MHD_INTERNAL MHD_FN_PAR_NONNULL_ALL_
MHD_FN_PAR_OUT_ (2) bool
mhd_tls_gnu_conn_get_tls_ver (struct mhd_TlsGnuConnData *restrict c_tls,
                              struct mhd_StctTlsVersion *restrict tls_ver_out)
{
  gnutls_protocol_t gtls_tls_ver;

  mhd_assert (c_tls->dbg.is_tls_handshake_completed);

  gtls_tls_ver = gnutls_protocol_get_version (c_tls->sess);
#if GNUTLS_VERSION_NUMBER >= 0x030603
  if (GNUTLS_TLS1_3 == gtls_tls_ver)
    tls_ver_out->tls_ver = MHD_TLS_VERSION_1_3;
  else
#endif
  if (GNUTLS_TLS1_2 == gtls_tls_ver)
    tls_ver_out->tls_ver = MHD_TLS_VERSION_1_2;
  else if (GNUTLS_TLS1_1 == gtls_tls_ver)
    tls_ver_out->tls_ver = MHD_TLS_VERSION_1_1;
  else if (GNUTLS_TLS1_0 == gtls_tls_ver)
    tls_ver_out->tls_ver = MHD_TLS_VERSION_1_0;
  else if (GNUTLS_VERSION_UNKNOWN == gtls_tls_ver)
    return false; /* The TLS version cannot be detected */
  else
    /* The TLS version is known for GnuTLS, but cannot be mapped */
    tls_ver_out->tls_ver = MHD_TLS_VERSION_UNKNOWN;

  return true;
}


MHD_INTERNAL MHD_FN_PAR_NONNULL_ALL_ enum mhd_TlsAlpnProt
mhd_tls_gnu_conn_get_alpn_prot (struct mhd_TlsGnuConnData *restrict c_tls)
{
#ifdef mhd_TLS_GNU_HAS_ALPN
  gnutls_datum_t sel_prot;
#  ifdef mhd_HAVE_GNUTLS_ACME
  mhd_assert (NULL == c_tls->acme_cred.gnu);
#  endif /* mhd_HAVE_GNUTLS_ACME */

  if (GNUTLS_E_SUCCESS ==
      gnutls_alpn_get_selected_protocol (c_tls->sess, &sel_prot))
    return mhd_tls_alpn_decode_n (sel_prot.size,
                                  sel_prot.data);
#endif /* mhd_TLS_GNU_HAS_ALPN */

  return mhd_TLS_ALPN_PROT_NOT_SELECTED;
}


#ifdef mhd_HAVE_TLS_ACME
#  ifdef mhd_HAVE_GNUTLS_ACME
MHD_INTERNAL MHD_FN_PAR_NONNULL_ALL_ bool
mhd_tls_gnu_conn_is_acme (struct mhd_TlsGnuConnData *restrict c_tls)
{
  return (NULL != c_tls->acme_cred.gnu);
}


#  endif /* mhd_HAVE_GNUTLS_ACME */
#endif /* mhd_HAVE_TLS_ACME */
