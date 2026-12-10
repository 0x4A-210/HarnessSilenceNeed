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
 * @file src/mhd2/tls_gnu_funcs.h
 * @brief  The declarations of GnuTLS wrapper functions
 * @author Karlson2k (Evgeny Grin)
 */

#ifndef MHD_TLS_GNU_FUNCS_H
#define MHD_TLS_GNU_FUNCS_H 1

#include "mhd_sys_options.h"

#ifndef MHD_SUPPORT_GNUTLS
#  error This header can be used only if GnuTLS is enabled
#endif

#include "sys_bool_type.h"
#include "sys_base_types.h"

#include "mhd_status_code_int.h"

#include "mhd_tls_enums.h"
#include "mhd_tls_cred_ptr.h"

#include "mhd_socket_error.h"

/**
 * The structure with daemon-specific GnuTLS data
 */
struct mhd_TlsGnuDaemonData;    /* Forward declaration */

/**
 * The structure with credentials
 */
struct mhd_TlsGnuCredData;      /* Forward declaration */

/**
 * The structure with connection-specific GnuTLS data
 */
struct mhd_TlsGnuConnData;      /* Forward declaration */

union MHD_ConnInfoDynamicTlsSess; /* Forward declaration */

struct mhd_StctTlsVersion;      /* Forward declaration */

/* ** Global initialisation / de-initialisation ** */

/**
 * Globally initialise GnuTLS backend
 */
MHD_INTERNAL void
mhd_tls_gnu_global_init (void);

/* An alias for mhd_tls_gnu_global_init() */
#define mhd_tls_gnu_global_init_once()    mhd_tls_gnu_global_init ()

/* An alias for mhd_tls_gnu_global_init() */
#define mhd_tls_gnu_global_re_init()      mhd_tls_gnu_global_init ()

/**
 * Globally de-initialise GnuTLS backend
 */
MHD_INTERNAL void
mhd_tls_gnu_global_deinit (void);

/**
 * Check whether GnuTLS backend was successfully initialised globally
 * @return 'true' if backend has been successfully initialised,
 *         'false' if backend cannot be used
 */
MHD_INTERNAL bool
mhd_tls_gnu_is_inited_fine (void)
MHD_FN_PURE_;


/* ** Daemon initialisation / de-initialisation ** */

struct MHD_Daemon;      /* Forward declaration */
struct DaemonOptions;   /* Forward declaration */

/**
 * Check whether GnuTLS backend supports edge-triggered sockets polling
 * @param s the daemon settings
 * @return 'true' if the backend supports edge-triggered sockets polling,
 *         'false' if edge-triggered sockets polling cannot be used
 */
#define mhd_tls_gnu_is_edge_trigg_supported(s) (! 0)

#ifdef mhd_HAVE_TLS_ACME
/**
 * Check whether GnuTLS backend supports ACME ALPN challenge protocol
 * @param s the daemon settings
 * @return 'true' if the backend supports ACME ALPN challenge protocol,
 *         'false' otherwise
 */
#  ifdef mhd_HAVE_GNUTLS_ACME
#    define mhd_tls_gnu_is_acme_alpn_supported(s)   ((void)(s), (!0))
#  else  /* ! mhd_HAVE_GNUTLS_ACME */
#    define mhd_tls_gnu_is_acme_alpn_supported(s)   ((void)(s), (!!0))
#  endif /* mhd_HAVE_GNUTLS_ACME */
#endif /* mhd_HAVE_TLS_ACME */


/**
 * Allocate and initialise daemon TLS parameters
 * @param d the daemon handle
 * @param s the daemon settings
 * @param p_d_tls the pointer to variable to set the pointer to
 *                the daemon's TLS settings (allocated by this function)
 * @return #MHD_SC_OK on success (p_d_tls set to the allocated settings),
 *         error code otherwise
 */
MHD_INTERNAL mhd_StatusCodeInt
mhd_tls_gnu_daemon_init3 (struct MHD_Daemon *restrict d,
                          struct DaemonOptions *restrict s,
                          struct mhd_TlsGnuDaemonData **restrict p_d_tls)
MHD_FN_MUST_CHECK_RESULT_ MHD_FN_PAR_NONNULL_ALL_ MHD_FN_PAR_OUT_ (3);


/**
 * Allocate and initialise daemon TLS parameters
 * @param d the daemon handle
 * @param et if 'true' then sockets polling uses edge-triggering
 * @param s the daemon settings
 * @param p_d_tls the pointer to variable to set the pointer to
 *                the daemon's TLS settings (allocated by this function)
 * @return #MHD_SC_OK on success (p_d_tls set to the allocated settings),
 *         error code otherwise
 */
#define mhd_tls_gnu_daemon_init(d, et, s, p_d_tls)        \
        mhd_tls_gnu_daemon_init3 ((d),(s),(p_d_tls))

/**
 * De-initialise daemon TLS parameters (and free memory allocated for TLS
 * settings)
 * @param d_tls the pointer to the daemon's TLS settings
 */
MHD_INTERNAL void
mhd_tls_gnu_daemon_deinit (struct mhd_TlsGnuDaemonData *restrict d_tls)
MHD_FN_PAR_NONNULL_ALL_ MHD_FN_PAR_INOUT_ (1);

/**
 * Perform clean-up of TLS resources before thread closing.
 * Must be called before thread is closed, after any use of TLS functions
 * in the thread, but before de-initialisation of daemon's TLS data.
 * @param d_tls the pointer to  the daemon's TLS settings
 */
#define mhd_tls_gnu_thread_cleanup(d_tls)       ((void) 0)

/* ** Credentials creation / destruction ** */

#ifdef mhd_HAVE_GNUTLS_ACME
/**
 * Create TLS credentials from the provided certificate and key data
 *
 * Created credentials must be destroyed with #mhd_tls_gnu_cred_destroy_nodmn()
 * function before de-initialisation of the daemon's TLS settings.
 *
 * @param d_tls the pointer to the daemon's TLS settings
 * @param[out] pp_cred the backend-specific credentials pointer to initialise;
 *                     the GnuTLS member is set to the allocated credentials on
 *                     success and to NULL on failure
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
 *         other enum mhd_TlsCredCreateResult values on failure
 */
MHD_INTERNAL enum mhd_TlsCredCreateResult
mhd_tls_gnu_cred_create_nopl (struct mhd_TlsGnuDaemonData *restrict d_tls,
                              union mhd_TlsCredDataPtr *restrict pp_cred,
                              size_t cert_len,
                              const char *restrict cert,
                              size_t key_len,
                              const char *restrict key,
                              const char *restrict pass)
MHD_FN_MUST_CHECK_RESULT_
MHD_FN_PAR_NONNULL_ (1) MHD_FN_PAR_NONNULL_ (2)
MHD_FN_PAR_NONNULL_ (4) MHD_FN_PAR_NONNULL_ (6)
MHD_FN_PAR_OUT_ (2)
MHD_FN_PAR_IN_SIZE_ (4, 3) MHD_FN_PAR_IN_SIZE_ (6, 5)
MHD_FN_PAR_CSTR_ (4) MHD_FN_PAR_CSTR_ (6) MHD_FN_PAR_CSTR_ (7);

/**
 * Create TLS credentials from the provided certificate and key data.
 *
 * Created credentials must be destroyed with #mhd_tls_gnu_cred_destroy_nodmn()
 * function before de-initialisation of the daemon's TLS settings.
 *
 * @param d_tls the pointer to the daemon's TLS settings
 * @param[out] pp_c the backend-specific credentials pointer to initialise;
 *                  the GnuTLS member is set to the allocated credentials on
 *                  success and to NULL on failure
 * @param cert_l the length of the @p cert buffer, not including the
 *               zero-termination byte,
 *               must not be zero
 * @param cert the certificate data in PEM format, zero-terminated
 * @param k_l the length of the @p key buffer, not including the
 *            zero-termination byte,
 *            must not be zero
 * @param k the private key data in PEM format, zero-terminated
 * @param ps_l the length of the @p pass buffer, not including the
 *             zero-termination byte,
 *             must be zero if the @p pass is NULL
 * @param ps the password for the private key, zero-terminated,
 *           may be NULL if the private key is not password-protected
 * @return #mhd_TLS_CRED_CREATE_OK on success,
 *         other enum mhd_TlsCredCreateResult values on failure
 */
#  define mhd_tls_gnu_cred_create(d_tls, pp_c, cert_l, cert, k_l, k, ps_l, ps) \
        mhd_tls_gnu_cred_create_nopl((d_tls),(pp_c),(cert_l),(cert),\
                                     (k_l),(k),(((void)(ps_l)),(ps)))

/**
 * Release TLS credentials and free the allocated memory when no references
 * remain.
 *
 * @param cred the backend-specific credentials pointer to release; the GnuTLS
 *             member must be non-NULL
 */
MHD_INTERNAL void
mhd_tls_gnu_cred_destroy_nodmn (union mhd_TlsCredDataPtr cred)
MHD_FN_PAR_NONNULL_ALL_;

#else  /* ! mhd_HAVE_GNUTLS_ACME */
#  define mhd_tls_gnu_cred_create(d_tls, pp_c, cert_l, cert, k_l, k, ps_l, ps) \
        ((void)d_tls, (void)pp_c, (void)cert_l, (void)cert, \
         (void)k_l, (void)k, (void)ps_l, (void)ps, \
         mhd_TLS_CRED_CREATE_UNSUPPORTED)
#  define mhd_tls_gnu_cred_destroy_nodmn(cred)  ((void)(cred))
#endif /* ! mhd_HAVE_GNUTLS_ACME */

/**
 * Release TLS credentials and free the allocated memory when no references
 * remain.
 *
 * @param d_tls the pointer to the daemon's TLS settings
 * @param cred the backend-specific credentials pointer to release; the GnuTLS
 *             member must be non-NULL
 */
#define mhd_tls_gnu_cred_destroy(d_tls, cred) \
        do { (void)(d_tls); mhd_tls_gnu_cred_destroy_nodmn ((cred)); } while (0)

/* ** Connection initialisation / de-initialisation ** */

struct mhd_ConnSocket; /* Forward declaration */

/**
 * Get size size of the connection's TLS settings
 */
MHD_INTERNAL size_t
mhd_tls_gnu_conn_get_tls_size_v (void);

/**
 * Get size size of the connection's TLS settings
 * @param d_tls the pointer to the daemon's TLS settings
 */
#define mhd_tls_gnu_conn_get_tls_size(d_tls) \
        mhd_tls_gnu_conn_get_tls_size_v ()

/**
 * Initialise connection TLS settings
 * @param d_tls the daemon TLS settings
 * @param sk data about the socket for the connection
 * @param[out] c_tls the pointer to the allocated space for
 *                   the connection TLS settings
 * @return 'true' on success,
 *         'false' otherwise
 */
MHD_INTERNAL bool
mhd_tls_gnu_conn_init (const struct mhd_TlsGnuDaemonData *restrict d_tls,
                       const struct mhd_ConnSocket *sk,
                       struct mhd_TlsGnuConnData *restrict c_tls)
MHD_FN_MUST_CHECK_RESULT_ MHD_FN_PAR_NONNULL_ALL_ MHD_FN_PAR_OUT_ (3);

/**
 * De-initialise connection TLS settings.
 * The provided pointer is not freed/deallocated.
 * @param c_tls the initialised connection TLS settings
 */
MHD_INTERNAL void
mhd_tls_gnu_conn_deinit (struct mhd_TlsGnuConnData *restrict c_tls)
MHD_FN_PAR_NONNULL_ALL_;


/* ** TLS connection establishing ** */

/**
 * Perform TLS handshake
 * @param c_tls the connection TLS handle
 * @return #mhd_TLS_PROCED_SUCCESS if completed successfully
 *         or other enum mhd_TlsProcedureResult values
 */
MHD_INTERNAL enum mhd_TlsProcedureResult
mhd_tls_gnu_conn_handshake (struct mhd_TlsGnuConnData *restrict c_tls)
MHD_FN_MUST_CHECK_RESULT_ MHD_FN_PAR_NONNULL_ALL_;

/**
 * Perform shutdown of TLS layer
 * @param c_tls the connection TLS handle
 * @return #mhd_TLS_PROCED_SUCCESS if completed successfully
 *         or other enum mhd_TlsProcedureResult values
 */
MHD_INTERNAL enum mhd_TlsProcedureResult
mhd_tls_gnu_conn_shutdown (struct mhd_TlsGnuConnData *restrict c_tls)
MHD_FN_MUST_CHECK_RESULT_ MHD_FN_PAR_NONNULL_ALL_;


/* ** Data sending and receiving over TLS connection ** */

/**
 * Receive the data from the remote side over TLS connection
 *
 * @param c_tls the connection TLS handle
 * @param buf_size the size of the @a buf buffer
 * @param[out] buf the buffer to fill with the received data
 * @param[out] received the pointer to variable to get the size of the data
 *                      actually put to the @a buffer
 * @return mhd_SOCKET_ERR_NO_ERROR if receive succeed (the @a received gets
 *         the received size) or socket error
 */
MHD_INTERNAL enum mhd_SocketError
mhd_tls_gnu_conn_recv (struct mhd_TlsGnuConnData *restrict c_tls,
                       size_t buf_size,
                       char buf[MHD_FN_PAR_DYN_ARR_SIZE_ (buf_size)],
                       size_t *restrict received)
MHD_FN_PAR_NONNULL_ALL_ MHD_FN_PAR_OUT_SIZE_ (3, 2) MHD_FN_PAR_OUT_ (4);

/**
 * Check whether any incoming data is pending in the TLS buffers
 *
 * @param c_tls the connection TLS handle
 * @return 'true' if any incoming remote data is already pending (the TLS recv()
 *          call can be performed),
 *         'false' otherwise
 */
MHD_INTERNAL bool
mhd_tls_gnu_conn_has_data_in (struct mhd_TlsGnuConnData *restrict c_tls)
MHD_FN_PAR_NONNULL_ALL_;

/**
 * Send data to the remote side over TLS connection
 *
 * @param c_tls the connection TLS handle
 * @param buf_size the size of the @a buf (in bytes)
 * @param buf content of the buffer to send
 * @param[out] sent the pointer to get amount of actually sent bytes
 * @return mhd_SOCKET_ERR_NO_ERROR if send succeed (the @a sent gets
 *         the sent size) or socket error
 */
MHD_INTERNAL enum mhd_SocketError
mhd_tls_gnu_conn_send4 (struct mhd_TlsGnuConnData *restrict c_tls,
                        size_t buf_size,
                        const char buf[MHD_FN_PAR_DYN_ARR_SIZE_ (buf_size)],
                        size_t *restrict sent)
MHD_FN_PAR_NONNULL_ALL_ MHD_FN_PAR_IN_SIZE_ (3, 2) MHD_FN_PAR_OUT_ (4);

/**
 * Send data to the remote side over TLS connection
 *
 * @param c_tls the connection TLS handle
 * @param buf_size the size of the @a buf (in bytes)
 * @param buf content of the buffer to send
 * @param push_data set to 'false' if it is know that the data in the @a b
 *                  is incomplete (message or chunk),
 *                  set to 'true' if the data is complete or the final part
 * @param[out] sent the pointer to get amount of actually sent bytes
 * @return mhd_SOCKET_ERR_NO_ERROR if send succeed (the @a sent gets
 *         the sent size) or socket error
 */
#define mhd_tls_gnu_conn_send(c_tls, buf_size, buf, push_data, sent) \
        mhd_tls_gnu_conn_send4 (c_tls,buf_size,buf,sent)

/* ** TLS connection information ** */

/**
 * Check whether the connection is using "custom transport" functions.
 * "Custom transport" means that data sending and receiving over system
 * sockets is performed by MHD callbacks.
 * When "custom transport" is used, backend TLS send/recv functions are:
 * * perform additional syscalls (socket options) for data pushing/buffering,
 * * change socket states like corked, NO_DELAY, both by syscalls and in
 *   MHD socket metadata,
 * * set disconnect error from the system reported socket error.
 *
 * @param c_tls the connection TLS handle
 * @return boolean 'true' if custom transport is used,
 *         boolean 'false' otherwise
 */
#define mhd_tls_gnu_conn_has_cstm_tr(c_tls)    (! ! 0)

/**
 * Get the TLS session used in connection
 * @param c_tls the connection TLS handle
 * @param tls_sess_out the pointer to variable to be set to the TLS session
 *                     handle
 */
MHD_INTERNAL void
mhd_tls_gnu_conn_get_tls_sess (
  struct mhd_TlsGnuConnData *restrict c_tls,
  union MHD_ConnInfoDynamicTlsSess *restrict tls_sess_out)
MHD_FN_PAR_NONNULL_ALL_ MHD_FN_PAR_OUT_ (2);

/**
 * Get the TLS version used in connection
 * @param c_tls the connection TLS handle
 * @param tls_ver_out the pointer to variable to be set to the TLS version
 * @return 'true' is TLS version information set successfully,
 *         'false' if TLS version information cannot be obtained or mapped
 */
MHD_INTERNAL bool
mhd_tls_gnu_conn_get_tls_ver (struct mhd_TlsGnuConnData *restrict c_tls,
                              struct mhd_StctTlsVersion *restrict tls_ver_out)
MHD_FN_PAR_NONNULL_ALL_ MHD_FN_PAR_OUT_ (2);

/**
 * Get a protocol selected by ALPN
 * @param c_tls the connection TLS handle
 * @return the selected protocol code
 */
MHD_INTERNAL enum mhd_TlsAlpnProt
mhd_tls_gnu_conn_get_alpn_prot (struct mhd_TlsGnuConnData *restrict c_tls)
MHD_FN_PAR_NONNULL_ALL_;

#ifdef mhd_HAVE_TLS_ACME
/**
 * Check whether the connection is ACME ALPN challenge connection
 * @param c_tls the connection TLS handle
 * @return 'true' if the connection is ACME ALPN challenge connection,
 *         'false' otherwise
 */
#  ifdef mhd_HAVE_GNUTLS_ACME
MHD_INTERNAL bool
mhd_tls_gnu_conn_is_acme (struct mhd_TlsGnuConnData *restrict c_tls)
MHD_FN_PAR_NONNULL_ALL_;

#  else  /* ! mhd_HAVE_GNUTLS_ACME */
#    define mhd_tls_gnu_conn_is_acme(c_tls) (((void)(c_tls)), (!!0))
#  endif /* ! mhd_HAVE_GNUTLS_ACME */
#endif /* mhd_HAVE_TLS_ACME */


#endif /* ! MHD_TLS_GNU_FUNCS_H */
