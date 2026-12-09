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
 * @file src/mhd2/mhd_locksrw.h
 * @brief  Header for platform-independent RW-locks abstraction
 * @author Karlson2k (Evgeny Grin)
 *
 * Provides basic abstraction for read-write locks.
 * On some platforms read-only lock can be implemented as full lock.
 * Any functions can be implemented as macro unless explicitly marked
 * otherwise.
 * Any function argument can be skipped in macro, so avoid
 * variable modification in function parameters.
 *
 * @warning Unlike pthread functions, most of functions return
 *          nonzero on success.
 */

#ifndef MHD_LOCKSRW_H
#define MHD_LOCKSRW_H 1

#include "mhd_sys_options.h"

#ifdef MHD_SUPPORT_THREADS

#  if defined(mhd_THREADS_KIND_POSIX) && defined(HAVE_PTHREAD_RWLOCKS)
/**
 * The RW-lock is pthreads RW-lock
 */
#    define mhd_LOCKRW_KIND_PTHREAD     1
#    define mhd_LOCKRW_NATIVE           1
#    define mhd_LOCKRW_IMPLEMENTED      1
#    include <pthread.h>
#    include "sys_null_macro.h"
#  endif

#  if !defined(mhd_LOCKRW_IMPLEMENTED) && defined(mhd_THREADS_KIND_W32)
#    include "sys_w32_ver.h"
#    if _WIN32_WINNT >= 0x0600 /* Vista or later */
/**
 * The RW-lock is W32 SRW lock
 */
#      define mhd_LOCKRW_KIND_W32_SRW   1
#      define mhd_LOCKRW_NATIVE         1
#      define mhd_LOCKRW_IMPLEMENTED    1
#      if 0 /* _WIN32_WINNT >= 0x0602 */ /* Win8 or later */
            /* This include does not work as _ARM_ or _AMD64_ macros
               are missing */
#        include <synchapi.h>
#      else
#        include <windows.h>
#      endif
#    endif
#  endif

#  if !defined(mhd_LOCKRW_IMPLEMENTED)
#    include "mhd_locks.h"
#    if defined(mhd_MUTEX_IMPLEMENTED) && !defined(mhd_MUTEX_KIND_LOCKRW)
/**
 * The RW-lock is dumb mutex without shared read-lock support
 */
#      define mhd_LOCKRW_KIND_MUTEX     1
#      define mhd_LOCKRW_DUMB           1
#      define mhd_LOCKRW_IMPLEMENTED    1
#    endif
#  endif

#  if !defined(mhd_LOCKRW_IMPLEMENTED)
#    error No base RW-locks API is available.
#  endif

/* Sanity check */
#  ifdef mhd_LOCKRW_KIND_PTHREAD
#    ifndef mhd_LOCKRW_HAS_ONE_IMPLEMENTATION
#      define mhd_LOCKRW_HAS_ONE_IMPLEMENTATION 1
#    else
#      error Multiple RW-locks implementations are enabled simultaneously
#    endif
#  endif
#  ifdef mhd_LOCKRW_KIND_W32_SRW
#    ifndef mhd_LOCKRW_HAS_ONE_IMPLEMENTATION
#      define mhd_LOCKRW_HAS_ONE_IMPLEMENTATION 1
#    else
#      error Multiple RW-locks implementations are enabled simultaneously
#    endif
#  endif
#  ifdef mhd_LOCKRW_KIND_MUTEX
#    ifndef mhd_LOCKRW_HAS_ONE_IMPLEMENTATION
#      define mhd_LOCKRW_HAS_ONE_IMPLEMENTATION 1
#    else
#      error Multiple RW-locks implementations are enabled simultaneously
#    endif
#  endif
#  ifndef mhd_LOCKRW_HAS_ONE_IMPLEMENTATION
#    error Not all RW-locks kinds were checked
#  endif
#  undef mhd_LOCKRW_HAS_ONE_IMPLEMENTATION

#  include "mhd_panic.h"

#  if defined(mhd_LOCKRW_KIND_PTHREAD)
typedef pthread_rwlock_t mhd_lockrw;
#  elif defined(mhd_LOCKRW_KIND_W32_SRW)
typedef SRWLOCK mhd_lockrw;
#  elif defined(mhd_LOCKRW_KIND_MUTEX)
typedef mhd_mutex mhd_lockrw;
#  else
#    error RW-locks implementation is missing
#  endif

/**
 * Initialise a new rw-lock.
 * @param plock the pointer to the rw-lock
 * @return nonzero on success, zero otherwise
 */
#  if defined(mhd_LOCKRW_KIND_PTHREAD)
#    define mhd_lockrw_init(plock) (0 == pthread_rwlock_init ((plock), NULL))
#  elif defined(mhd_LOCKRW_KIND_W32_SRW)
#    define mhd_lockrw_init(plock) (InitializeSRWLock ((plock)), ! 0)
#  elif defined(mhd_LOCKRW_KIND_MUTEX)
#    define mhd_lockrw_init(plock) mhd_mutex_init((plock))
#  else
#    error RW-locks implementation is missing
#  endif

/**
 * The value to statically initialise rw-lock
 */
#  if defined(mhd_LOCKRW_KIND_PTHREAD)
#    if defined(PTHREAD_RWLOCK_WRITER_NONRECURSIVE_INITIALIZER_NP)
#      define mhd_LOCKRW_INITIALISER_STAT        \
              PTHREAD_RWLOCK_WRITER_NONRECURSIVE_INITIALIZER_NP
#    elif defined(PTHREAD_RWLOCK_INITIALIZER)
#      define mhd_LOCKRW_INITIALISER_STAT       PTHREAD_RWLOCK_INITIALIZER
#    elif defined(PTHREAD_RWLOCK_INITIALIZER_NP)
#      define mhd_LOCKRW_INITIALISER_STAT       PTHREAD_RWLOCK_INITIALIZER_NP
#    endif
#  elif defined(mhd_LOCKRW_KIND_W32_SRW)
#    if defined(SRWLOCK_INIT)
#      define mhd_LOCKRW_INITIALISER_STAT       SRWLOCK_INIT
#    endif
#  elif defined(mhd_LOCKRW_KIND_MUTEX)
#    if defined(mhd_MUTEX_INITIALISER_STAT)
#      define mhd_LOCKRW_INITIALISER_STAT       mhd_MUTEX_INITIALISER_STAT
#    endif
#  endif

#  ifdef mhd_LOCKRW_INITIALISER_STAT
/**
 *  Define static rw-lock and statically initialise it.
 */
#    define mhd_LOCKRW_STATIC_DEFN_INIT(l) \
            static mhd_lockrw l = mhd_LOCKRW_INITIALISER_STAT
#  endif

/**
 * Destroy previously initialised rw-lock.
 * @param plock the pointer to the rw-lock
 * @return nonzero on success, zero otherwise
 */
#  if defined(mhd_LOCKRW_KIND_PTHREAD)
#    define mhd_lockrw_destroy(plock) (0 == pthread_rwlock_destroy((plock)))
#  elif defined(mhd_LOCKRW_KIND_W32_SRW)
#    define mhd_lockrw_destroy(plock) ((void) (plock), ! 0)
#  elif defined(mhd_LOCKRW_KIND_MUTEX)
#    define mhd_lockrw_destroy(plock) mhd_mutex_destroy((plock))
#  else
#    error RW-locks implementation is missing
#  endif


/**
 * Acquire a read lock on previously initialised rw-lock.
 * If the write-lock was already locked by other thread, function blocks until
 * the rw-lock becomes available.
 * Behaviour is undefined if write or read lock has been already locked by
 * the same thread.
 * @param plock the pointer to the rw-lock
 * @return nonzero on success, zero otherwise
 */
#  if defined(mhd_LOCKRW_KIND_PTHREAD)
#    define mhd_lockrw_r_lock(plock) (0 == pthread_rwlock_rdlock((plock)))
#  elif defined(mhd_LOCKRW_KIND_W32_SRW)
#    define mhd_lockrw_r_lock(plock) (AcquireSRWLockShared((plock)), ! 0)
#  elif defined(mhd_LOCKRW_KIND_MUTEX)
#    define mhd_lockrw_r_lock(plock) mhd_mutex_lock((plock))
#  else
#    error RW-locks implementation is missing
#  endif


/**
 * Unlock previously read-locked rw-lock.
 * Behaviour is undefined if rw-lock has not been read-locked.
 * @param plock the pointer to the rw-lock
 * @return nonzero on success, zero otherwise
 */
#  if defined(mhd_LOCKRW_KIND_PTHREAD)
#    define mhd_lockrw_r_unlock(plock) (0 == pthread_rwlock_unlock((plock)))
#  elif defined(mhd_LOCKRW_KIND_W32_SRW)
#    define mhd_lockrw_r_unlock(plock) (ReleaseSRWLockShared((plock)), ! 0)
#  elif defined(mhd_LOCKRW_KIND_MUTEX)
#    define mhd_lockrw_r_unlock(plock) mhd_mutex_unlock((plock))
#  else
#    error RW-locks implementation is missing
#  endif


/**
 * Acquire a write lock on previously initialised rw-lock.
 * If the rw-lock was already locked by other thread, function blocks until
 * the rw-lock becomes available.
 * Behaviour is undefined if write or read lock has been already locked by
 * the same thread.
 * @param plock the pointer to the rw-lock
 * @return nonzero on success, zero otherwise
 */
#  if defined(mhd_LOCKRW_KIND_PTHREAD)
#    define mhd_lockrw_w_lock(plock) (0 == pthread_rwlock_wrlock((plock)))
#  elif defined(mhd_LOCKRW_KIND_W32_SRW)
#    define mhd_lockrw_w_lock(plock) (AcquireSRWLockExclusive((plock)), ! 0)
#  elif defined(mhd_LOCKRW_KIND_MUTEX)
#    define mhd_lockrw_w_lock(plock) mhd_mutex_lock((plock))
#  else
#    error RW-locks implementation is missing
#  endif


/**
 * Unlock previously write-locked rw-lock.
 * Behaviour is undefined if rw-lock has not been write-locked.
 * @param plock the pointer to the rw-lock
 * @return nonzero on success, zero otherwise
 */
#  if defined(mhd_LOCKRW_KIND_PTHREAD)
#    define mhd_lockrw_w_unlock(plock) (0 == pthread_rwlock_unlock((plock)))
#  elif defined(mhd_LOCKRW_KIND_W32_SRW)
#    define mhd_lockrw_w_unlock(plock) (ReleaseSRWLockExclusive((plock)), ! 0)
#  elif defined(mhd_LOCKRW_KIND_MUTEX)
#    define mhd_lockrw_w_unlock(plock) mhd_mutex_unlock((plock))
#  else
#    error RW-locks implementation is missing
#  endif

/**
 * Destroy previously initialised rw-lock and abort execution if error is
 * detected.
 * @param plock the pointer to the rw-lock
 */
#  define mhd_lockrw_destroy_chk(plock) do {          \
            if (! mhd_lockrw_destroy((plock)))         \
              MHD_PANIC ("Failed to destroy rw-lock."); \
          } while (0)

/**
 * Acquire a read lock on previously initialised rw-lock.
 * If the write-lock was already locked by other thread, function blocks until
 * the rw-lock becomes available.
 * If error is detected, execution is aborted.
 * Behaviour is undefined if write or read lock has been already locked by
 * the same thread.
 * @param plock the pointer to the rw-lock
 */
#  define mhd_lockrw_r_lock_chk(plock) do {             \
            if (! mhd_lockrw_r_lock((plock)))            \
              MHD_PANIC ("Failed to read-lock rw-lock."); \
          } while (0)

/**
 * Unlock previously read-locked rw-lock.
 * If error is detected, execution is aborted.
 * Behaviour is undefined if rw-lock has not been read-locked.
 * @param plock the pointer to the rw-lock
 */
#  define mhd_lockrw_r_unlock_chk(plock) do {             \
            if (! mhd_lockrw_r_unlock((plock)))            \
              MHD_PANIC ("Failed to read-unlock rw-lock."); \
          } while (0)

/**
 * Acquire a write lock on previously initialised rw-lock.
 * If the rw-lock was already locked by other thread, function blocks until
 * the rw-lock becomes available.
 * If error is detected, execution is aborted.
 * Behaviour is undefined if write or read lock has been already locked by
 * the same thread.
 * @param plock the pointer to the rw-lock
 */
#  define mhd_lockrw_w_lock_chk(plock) do {              \
            if (! mhd_lockrw_w_lock((plock)))             \
              MHD_PANIC ("Failed to write-lock rw-lock."); \
          } while (0)

/**
 * Unlock previously write-locked rw-lock.
 * If error is detected, execution is aborted.
 * Behaviour is undefined if rw-lock has not been write-locked.
 * @param plock the pointer to the rw-lock
 */
#  define mhd_lockrw_w_unlock_chk(plock) do {              \
            if (! mhd_lockrw_w_unlock((plock)))             \
              MHD_PANIC ("Failed to write-unlock rw-lock."); \
          } while (0)

#else  /* ! MHD_SUPPORT_THREADS */

#  define mhd_lockrw_init(ignored) (! 0)
#  define mhd_LOCKRW_INITIALISER_STAT /* empty */
#  define mhd_LOCKRW_STATIC_DEFN_INIT(ignored) /* nothing */
#  define mhd_lockrw_destroy(ignored) (! 0)
#  define mhd_lockrw_destroy_chk(ignored) ((void) 0)
#  define mhd_lockrw_r_lock(ignored) (! 0)
#  define mhd_lockrw_r_lock_chk(ignored) ((void) 0)
#  define mhd_lockrw_r_unlock(ignored) (! 0)
#  define mhd_lockrw_r_unlock_chk(ignored) ((void) 0)
#  define mhd_lockrw_w_lock(ignored) (! 0)
#  define mhd_lockrw_w_lock_chk(ignored) ((void) 0)
#  define mhd_lockrw_w_unlock(ignored) (! 0)
#  define mhd_lockrw_w_unlock_chk(ignored) ((void) 0)

#endif /* ! MHD_SUPPORT_THREADS */

#endif /* ! MHD_LOCKSRW_H */
