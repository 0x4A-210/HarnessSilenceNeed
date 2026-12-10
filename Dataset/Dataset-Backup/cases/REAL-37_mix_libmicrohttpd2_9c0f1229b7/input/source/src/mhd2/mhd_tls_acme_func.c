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
 * @file src/mhd2/mhd_tls_acme_func.c
 * @brief  ALPN challenge functions for ACME protocol
 * @author Karlson2k (Evgeny Grin)
 */

#include "mhd_sys_options.h"

#include "sys_base_types.h"

#include "sys_malloc.h"
#include <string.h>

#include "mhd_assert.h"
#include "mhd_assume.h"
#include "mhd_unreachable.h"
#include "mhd_predict.h"

#include "mhd_locksrw.h"
#include "mhd_dlinked_list.h"
#include "mhd_tls_certs_list.h"
#include "mhd_daemon.h"

#include "mhd_str.h"

#include "daemon_logger.h"
#include "daemon_funcs.h"

#include "mhd_tls_funcs.h"

#include "mhd_tls_acme_func.h"

#include "mhd_public_api.h"

#ifdef mhd_HAVE_TLS_ACME

MHD_INTERNAL MHD_FN_PAR_NONNULL_ALL_ MHD_FN_MUST_CHECK_RESULT_
mhd_StatusCodeInt
mhd_daemon_acme_certs_init (struct MHD_Daemon *d)
{
  enum MHD_StatusCode res;
  mhd_assert (!mhd_D_HAS_MASTER (d));
  mhd_assert (mhd_D_HAS_TLS (d));
  mhd_assert (mhd_DAEMON_STATE_STARTING == d->state);

#  ifndef HAVE_NULL_PTR_ALL_ZEROS
  mhd_DLINKEDL_INIT_LIST (&(d->acme.alpn), certs);
#  endif /* HAVE_NULL_PTR_ALL_ZEROS */

  res = MHD_SC_OK;
  if (!mhd_lockrw_init (&(d->acme.alpn.certs_lock)))
  {
    mhd_LOG_MSG (d,
                 MHD_SC_MUTEX_INIT_FAILURE,
                 "Failed to initialise RW-lock for ACME ALPN certificates");
    res = MHD_SC_MUTEX_INIT_FAILURE;
  }

  return (mhd_StatusCodeInt)res;
}


/**
 * Destroy ACME certificate item
 * @param d the daemon object
 * @param item the item to destroy
 */
static MHD_FN_PAR_NONNULL_ALL_ void
acme_cert_destroy (struct MHD_Daemon *d,
                   struct mhd_TlsCertEntry *item)
{
  mhd_tls_cred_destroy (d->tls,
                        item->cert_data);
  free (item);
}


/**
 * Destroy detached DL-linked list of ACME certificates
 * @param d the daemon object
 * @param first the first member of the DL-linked list, NULL is tolerated
 */
static MHD_FN_PAR_NONNULL_ (1) void
acme_certs_list_destroy (struct MHD_Daemon *d,
                         struct mhd_TlsCertEntry *first)
{
  struct mhd_TlsCertEntry *entry = first;

  while (NULL != entry)
  {
    struct mhd_TlsCertEntry *next = mhd_DLINKEDL_GET_NEXT (entry, certs);
    acme_cert_destroy (d,
                       entry);
    entry = next;
  }
}


MHD_INTERNAL MHD_FN_PAR_NONNULL_ALL_ void
mhd_daemon_acme_certs_deinit (struct MHD_Daemon *d)
{
  mhd_assert (!mhd_D_HAS_MASTER (d));
  mhd_assert (mhd_D_HAS_TLS (d));
  mhd_assert ((mhd_DAEMON_STATE_STARTING == d->state) /* Failed start rewinding */
              || (mhd_DAEMON_STATE_STOPPING == d->state));

  mhd_lockrw_destroy_chk (&(d->acme.alpn.certs_lock));

  acme_certs_list_destroy (d,
                           mhd_DLINKEDL_GET_FIRST (&(d->acme.alpn), certs));
}


#endif /* mhd_HAVE_TLS_ACME */


MHD_EXTERN_ MHD_FN_PAR_NONNULL_ (1) MHD_FN_PAR_NONNULL_ (3)
MHD_FN_PAR_NONNULL_ (4) MHD_FN_PAR_CSTR_ (2) MHD_FN_PAR_CSTR_ (3)
MHD_FN_PAR_CSTR_ (4) MHD_FN_PAR_CSTR_ (5) enum MHD_StatusCode
MHD_daemon_acme_alpn_cert_add (struct MHD_Daemon *MHD_RESTRICT daemon,
                               const char *MHD_RESTRICT domain,
                               const char *MHD_RESTRICT cert,
                               const char *MHD_RESTRICT key,
                               const char *MHD_RESTRICT password)
{
#ifdef mhd_HAVE_TLS_ACME
  const size_t domain_len = (NULL != domain) ? strlen (domain) : 0u;
  const size_t cert_len = strlen (cert);
  const size_t key_len = strlen (key);
  const size_t password_len = (NULL != password) ? strlen (password) : 0u;
  size_t alloc_size;
  struct mhd_TlsCertEntry *new_entry;
  char *str_store;
  enum MHD_StatusCode res;

  mhd_assert (!mhd_D_HAS_MASTER (daemon));
  if (mhd_DAEMON_STATE_STARTED > daemon->state)
    return MHD_SC_TOO_EARLY;
  if (mhd_DAEMON_STATE_STARTED < daemon->state)
    return MHD_SC_TOO_LATE;

  if (!mhd_D_HAS_TLS (daemon))
    return MHD_SC_DAEMON_HAS_TLS_DISABLED;

  if ((0u == domain_len) && (NULL != domain))
    return MHD_SC_PARAM_EMPTY;

  if ((0u == cert_len) || (0u == key_len))
    return MHD_SC_TLS_CONF_BAD_CERT;

  alloc_size = sizeof(*new_entry);
  alloc_size += domain_len + 1u;
  if (mhd_COND_HARDLY_EVER (alloc_size <= domain_len))
    return MHD_SC_DAEMON_MEM_ALLOC_FAILURE;

  new_entry =
    (struct mhd_TlsCertEntry *)
    malloc (alloc_size);
  if (NULL == new_entry)
    return MHD_SC_DAEMON_MEM_ALLOC_FAILURE;

  str_store = (char *)(new_entry + 1u);

  if (NULL != domain)
  {
    mhd_str_to_lowercase_bin_n (domain_len + 1u, domain, str_store);
    new_entry->domain.len = domain_len;
    new_entry->domain.cstr = str_store;
  }
  else
  {
    new_entry->domain.len = 0u;
    new_entry->domain.cstr = NULL;
  }

  switch (mhd_tls_cred_create (daemon->tls,
                               &(new_entry->cert_data),
                               cert_len,
                               cert,
                               key_len,
                               key,
                               password_len,
                               password))
  {
  case mhd_TLS_CRED_CREATE_OK:
    res = MHD_SC_OK;
    break;

  case mhd_TLS_CRED_CREATE_BAD_CRED_DATA:
    res = MHD_SC_TLS_CONF_BAD_CERT;
    break;

  case mhd_TLS_CRED_CREATE_ALLOC_FAILED:
    res = MHD_SC_DAEMON_MEM_ALLOC_FAILURE;
    break;

  case mhd_TLS_CRED_CREATE_UNSUPPORTED:
    res = MHD_SC_TLS_BACKEND_OPERATION_UNSUPPORTED;
    break;

  case mhd_TLS_CRED_CREATE_FAILED:
    res = MHD_SC_TLS_BACKEND_ERROR;
    break;

  default:
    mhd_UNREACHABLE ();
    res = MHD_SC_INTERNAL_ERROR;
    break;
  }

  if (MHD_SC_OK == res)
  {
    mhd_DLINKEDL_INIT_LINKS (new_entry, certs);

    if (mhd_lockrw_w_lock (&(daemon->acme.alpn.certs_lock)))
    {
      struct mhd_TlsCertEntry *old_entry;

      if (0u != domain_len)
      {
        for (old_entry = mhd_DLINKEDL_GET_FIRST (&(daemon->acme.alpn), certs);
             NULL != old_entry;
             old_entry = mhd_DLINKEDL_GET_NEXT (old_entry, certs))
        {
          if ((domain_len == old_entry->domain.len)
              && (0 == memcmp (new_entry->domain.cstr,
                               old_entry->domain.cstr,
                               domain_len)))
            break;
        }
      }
      else
      {
        for (old_entry = mhd_DLINKEDL_GET_FIRST (&(daemon->acme.alpn), certs);
             NULL != old_entry;
             old_entry = mhd_DLINKEDL_GET_NEXT (old_entry, certs))
        {
          if (0u == old_entry->domain.len)
            break;
        }
      }

      if (NULL != old_entry)
        mhd_DLINKEDL_DEL (&(daemon->acme.alpn), old_entry, certs);

      mhd_DLINKEDL_INS_LAST (&(daemon->acme.alpn), new_entry, certs);

      mhd_lockrw_w_unlock_chk (&(daemon->acme.alpn.certs_lock));

      /* Destroy content of removed item */
      if (NULL != old_entry)
        acme_cert_destroy (daemon,
                           old_entry);

      return MHD_SC_OK;
    }
    else
      res = MHD_SC_MUTEX_LOCK_FAILED;

    mhd_tls_cred_destroy (daemon->tls,
                          new_entry->cert_data);
  }
  free (new_entry);

  mhd_assert (MHD_SC_OK != res);
  return res;
#else  /* ! mhd_HAVE_TLS_ACME */
  (void)daemon;
  (void)domain;
  (void)cert;
  (void)key;
  (void)password;

  return MHD_SC_TLS_BACKEND_OPERATION_UNSUPPORTED;
#endif /* ! mhd_HAVE_TLS_ACME */
}


MHD_EXTERN_ MHD_FN_PAR_NONNULL_ (1) MHD_FN_PAR_CSTR_ (2) enum MHD_StatusCode
MHD_daemon_acme_alpn_cert_del (struct MHD_Daemon *MHD_RESTRICT daemon,
                               const char *domain)
{
#ifdef mhd_HAVE_TLS_ACME
  struct mhd_TlsCertEntry *check;
  size_t domain_len;

  mhd_assert (!mhd_D_HAS_MASTER (daemon));

  if (mhd_DAEMON_STATE_STARTED > daemon->state)
    return MHD_SC_TOO_EARLY;
  if (mhd_DAEMON_STATE_STARTED < daemon->state)
    return MHD_SC_TOO_LATE;

  if (!mhd_D_HAS_TLS (daemon))
    return MHD_SC_DAEMON_HAS_TLS_DISABLED;

  if (NULL == domain)
  {
    struct mhd_TlsCertEntry *first;

    if (!mhd_lockrw_w_lock (&(daemon->acme.alpn.certs_lock)))
      return MHD_SC_MUTEX_LOCK_FAILED;

    first = mhd_DLINKEDL_GET_FIRST (&(daemon->acme.alpn), certs);
    /* Detach the list from the daemon */
    mhd_DLINKEDL_INIT_LIST (&(daemon->acme.alpn), certs);
    /* Early unlock */
    mhd_lockrw_w_unlock_chk (&(daemon->acme.alpn.certs_lock));
    /* Destroy content of detached list */
    acme_certs_list_destroy (daemon,
                             first);
    return MHD_SC_OK;
  }

  domain_len = strlen (domain);
  if (0u == domain_len)
    return MHD_SC_PARAM_EMPTY;

  if (!mhd_lockrw_w_lock (&(daemon->acme.alpn.certs_lock)))
    return MHD_SC_MUTEX_LOCK_FAILED;

  for (check = mhd_DLINKEDL_GET_FIRST (&(daemon->acme.alpn), certs);
       NULL != check;
       check = mhd_DLINKEDL_GET_NEXT (check, certs))
  {
    if ((domain_len == check->domain.len)
        && mhd_str_equal_lowercase_bin_n (domain,
                                          check->domain.cstr,
                                          domain_len))
    {
      mhd_DLINKEDL_DEL (&(daemon->acme.alpn), check, certs);
      break;
    }
  }

  /* Early unlock */
  mhd_lockrw_w_unlock_chk (&(daemon->acme.alpn.certs_lock));

  if (NULL == check)
    return MHD_SC_ITEM_NOT_FOUND;

  /* Destroy content of removed item */
  acme_cert_destroy (daemon,
                     check);

  return MHD_SC_OK;
#else  /* ! mhd_HAVE_TLS_ACME */
  (void)daemon;
  (void)domain;
  return MHD_SC_TLS_BACKEND_OPERATION_UNSUPPORTED;
#endif /* ! mhd_HAVE_TLS_ACME */
}


#ifdef mhd_HAVE_TLS_ACME
MHD_INTERNAL MHD_FN_PAR_NONNULL_ALL_ MHD_FN_RETURNS_NONNULL_
struct mhd_TlsCertsList *
mhd_daemon_get_acme_certs (struct MHD_Daemon *d)
{
  struct MHD_Daemon *const master = mhd_daemon_get_master_daemon (d);
  mhd_assert ((mhd_DAEMON_STATE_STARTING == master->state)
              || (mhd_D_HAS_TLS (d)));
  mhd_assert ((mhd_DAEMON_STATE_STARTING == master->state)
              || (mhd_D_HAS_TLS (master)));

  return &(master->acme.alpn);
}


MHD_INTERNAL MHD_FN_PAR_NONNULL_ALL_ bool
mhd_daemon_has_acme_certs (struct mhd_TlsCertsList *restrict acme_certs)
{
#  ifdef MHD_USE_THREAD_SYNC_EXTRA_CAUTION
  bool ret;

  mhd_lockrw_r_lock_chk (&(acme_certs->certs_lock));
  ret = (NULL != mhd_DLINKEDL_GET_LAST (acme_certs, certs));
  mhd_lockrw_r_unlock_chk (&(acme_certs->certs_lock));

  return ret;
#  else  /* ! MHD_USE_THREAD_SYNC_EXTRA_CAUTION */
  /* Fast check without locking.
     Hypothetically on platforms with non-atomic pointer updates there is
     a chance that NULL will be matched when updating specific non-NULL
     pointer to another non-NULL pointer, but this is very unlikely and
     the worst possible outcome it skipping a single ACME ALPN challenge
     when ACME certificates are being added or removed at precisely the same
     time. */
  return (NULL != mhd_DLINKEDL_GET_LAST (acme_certs, certs));
#  endif /* ! MHD_USE_THREAD_SYNC_EXTRA_CAUTION */
}


MHD_INTERNAL MHD_FN_MUST_CHECK_RESULT_ MHD_FN_PAR_NONNULL_ALL_
MHD_FN_PAR_IN_SIZE_ (3, 2) const union mhd_TlsCredDataPtr *
mhd_daemon_acme_cert_get_r_lock (struct mhd_TlsCertsList *restrict acme_certs,
                                 size_t domain_len,
                                 const char *restrict domain)
{
  const struct mhd_TlsCertEntry *check;
  const struct mhd_TlsCertEntry *any;

  mhd_ASSUME (0u != domain_len);

  any = NULL;

  mhd_lockrw_r_lock_chk (&(acme_certs->certs_lock));

  for (check = mhd_DLINKEDL_GET_FIRST (acme_certs, certs);
       NULL != check;
       check = mhd_DLINKEDL_GET_NEXT (check, certs))
  {
    if ((domain_len == check->domain.len)
        && mhd_str_equal_lowercase_bin_n (domain,
                                          check->domain.cstr,
                                          domain_len))
      break;
    else if (NULL == check->domain.cstr)
    {
      mhd_assert (NULL == any);
      any = check;
    }

  }

  if (NULL == check)
    check = any;

  if (NULL == check)
    mhd_lockrw_r_unlock_chk (&(acme_certs->certs_lock));

  return (NULL == check) ? NULL : &(check->cert_data);
}


MHD_INTERNAL MHD_FN_PAR_NONNULL_ALL_ void
mhd_daemon_acme_cert_r_unlock (struct mhd_TlsCertsList *restrict acme_certs)
{
#  ifdef MHD_SUPPORT_THREADS
  mhd_lockrw_r_unlock_chk (&(acme_certs->certs_lock));
#  else  /* ! MHD_SUPPORT_THREADS */
  (void)acme_certs;
#  endif /* ! MHD_SUPPORT_THREADS */
}


#endif /* mhd_HAVE_TLS_ACME */
