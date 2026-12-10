/* SPDX-License-Identifier: LGPL-2.1-or-later OR (GPL-2.0-or-later WITH eCos-exception-2.0) */
/*
  This file is part of GNU libmicrohttpd.
  Copyright (C) 2016-2026 Evgeny Grin (Karlson2k)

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
 * @file src/mhd2/mhd_locks.h
 * @brief  Header for platform-independent locks abstraction
 * @author Karlson2k (Evgeny Grin)
 * @author Christian Grothoff
 *
 * Provides basic abstraction for locks/mutex.
 * Any functions can be implemented as macro on some platforms
 * unless explicitly marked otherwise.
 * Any function argument can be skipped in macro, so avoid
 * variable modification in function parameters.
 *
 * @warning Unlike pthread functions, most of functions return
 *          nonzero on success.
 */

#ifndef MHD_LOCKS_H
#define MHD_LOCKS_H 1

#include "mhd_sys_options.h"

#ifdef MHD_SUPPORT_THREADS

#  if defined(HAVE_PTHREAD_H) && defined(mhd_THREADS_KIND_POSIX)
/**
 * The mutex is POSIX Threads' mutex
 */
#    define mhd_MUTEX_KIND_PTHREAD      1
#    define mhd_MUTEX_IMPLEMENTED       1
#    include <pthread.h>
#    include "sys_null_macro.h"
#  endif

#  if !defined(mhd_MUTEX_IMPLEMENTED) && defined(mhd_THREADS_KIND_W32)
#    include "sys_w32_ver.h"
/* Define MHD_NO_W32_SRWLOCKS_MUTEX to force use critical section on W32 */
#    if _WIN32_WINNT >= 0x0600 /* Vista or later */ && \
  !defined(MHD_NO_W32_SRWLOCKS_MUTEX)
#      include "mhd_locksrw.h"
#      if defined(mhd_LOCKRW_KIND_W32_SRW) && !defined(mhd_LOCKRW_KIND_MUTEX)
/**
 * The mutex is W32 SRW lock
 */
#        define mhd_MUTEX_KIND_W32_SRW  1
#        define mhd_MUTEX_KIND_LOCKRW   1
#        define mhd_MUTEX_IMPLEMENTED   1
#      endif
#    endif
#    ifndef mhd_MUTEX_IMPLEMENTED
/**
 * The mutex is W32 Critical Section
 */
#      define mhd_MUTEX_KIND_W32_CS     1
#      define mhd_MUTEX_IMPLEMENTED     1
#      if 0 /* _WIN32_WINNT >= 0x0602 */ /* Win8 or later */
/* This include does not work as _ARM_ or _AMD64_ macros
           are missing */
#        include <synchapi.h>
#      else
#        include <windows.h>
#      endif
#    endif
#  endif

#  ifndef mhd_MUTEX_IMPLEMENTED
#    include "mhd_locksrw.h"
#    if defined(mhd_LOCKRW_IMPLEMENTED) && !defined(mhd_LOCKRW_KIND_MUTEX)
/**
 * The mutex is RW-lock
 */
#      define mhd_MUTEX_KIND_LOCKRW   1
#      define mhd_MUTEX_IMPLEMENTED   1
#    endif
#  endif

#  ifndef mhd_MUTEX_IMPLEMENTED
#    error No base mutex API is available.
#  endif

/* Sanity check */
#  ifdef mhd_MUTEX_KIND_PTHREAD
#    ifndef mhd_MUTEX_HAS_ONE_IMPLEMENTATION
#      define mhd_MUTEX_HAS_ONE_IMPLEMENTATION  1
#    else
#      error Multiple mutex implementations are enabled simultaneously
#    endif
#  endif
#  ifdef mhd_MUTEX_KIND_LOCKRW
#    ifndef mhd_MUTEX_HAS_ONE_IMPLEMENTATION
#      define mhd_MUTEX_HAS_ONE_IMPLEMENTATION  1
#    else
#      error Multiple mutex implementations are enabled simultaneously
#    endif
#  endif
#  ifdef mhd_MUTEX_KIND_W32_CS
#    ifndef mhd_MUTEX_HAS_ONE_IMPLEMENTATION
#      define mhd_MUTEX_HAS_ONE_IMPLEMENTATION  1
#    else
#      error Multiple mutex implementations are enabled simultaneously
#    endif
#  endif
#  ifndef mhd_MUTEX_HAS_ONE_IMPLEMENTATION
#    error Not all mutex kinds were checked
#  endif
#  undef mhd_MUTEX_HAS_ONE_IMPLEMENTATION

#  include "mhd_panic.h"

#  if defined(mhd_MUTEX_KIND_PTHREAD)
typedef pthread_mutex_t mhd_mutex;
#  elif defined(mhd_MUTEX_KIND_W32_CS)
typedef CRITICAL_SECTION mhd_mutex;
#  elif defined(mhd_MUTEX_KIND_LOCKRW)
typedef mhd_lockrw mhd_mutex;
#  endif

/**
 * Initialise a new mutex.
 * @param pmutex the pointer to the mutex
 * @return nonzero on success, zero otherwise
 */
#  if defined(mhd_MUTEX_KIND_PTHREAD)
#    define mhd_mutex_init(pmutex) (0 == pthread_mutex_init((pmutex), NULL))
#  elif defined(mhd_MUTEX_KIND_W32_CS)
#    if _WIN32_WINNT < 0x0600
/* Before Vista */
#      define mhd_mutex_init(pmutex) \
              (InitializeCriticalSectionAndSpinCount((pmutex), 0))
#    else
/* The function always succeed starting from Vista */
#      define mhd_mutex_init(pmutex) \
              (((void) InitializeCriticalSection(pmutex)), ! 0)
#    endif
#  elif defined(mhd_MUTEX_KIND_LOCKRW)
#    define mhd_mutex_init(pmutex) mhd_lockrw_init((pmutex))
#  else
#    error Mutex implementation is missing
#  endif

/**
 * Initialise a new mutex for short locks.
 *
 * Initialised mutex is optimised for locks held only for very short period of
 * time. It should be used when only a single or just a few variables are
 * modified under the lock.
 *
 * @param pmutex the pointer to the mutex
 * @return nonzero on success, zero otherwise
 */
#  ifdef mhd_MUTEX_KIND_W32_CS
#    if _WIN32_WINNT < 0x0600
/* Before Vista */
#      define mhd_mutex_init_short(pmutex) \
              (InitializeCriticalSectionAndSpinCount((pmutex), 128))
#    else
/* The function always succeed starting from Vista */
#      define mhd_mutex_init_short(pmutex) \
         ((void) InitializeCriticalSectionAndSpinCount((pmutex), 128), ! 0)
#    endif
#  endif

#  ifndef mhd_mutex_init_short
#    define mhd_mutex_init_short(pmutex) mhd_mutex_init ((pmutex))
#  endif

/**
 * The value to statically initialise mutex
 */
#  if defined(mhd_MUTEX_KIND_PTHREAD)
#    if !defined(NDEBUG) && defined(PTHREAD_ERRORCHECK_MUTEX_INITIALIZER_NP)
#      define mhd_MUTEX_INITIALISER_STAT \
              PTHREAD_ERRORCHECK_MUTEX_INITIALIZER_NP
#    elif defined(PTHREAD_MUTEX_INITIALIZER)
#      define mhd_MUTEX_INITIALISER_STAT       PTHREAD_MUTEX_INITIALIZER
#    endif
#  elif defined(mhd_MUTEX_KIND_LOCKRW)
#    if defined(mhd_LOCKRW_INITIALISER_STAT)
#      define mhd_MUTEX_INITIALISER_STAT       mhd_LOCKRW_INITIALISER_STAT
#    endif
#  endif

#  ifdef mhd_MUTEX_INITIALISER_STAT
/**
 *  Define static mutex and statically initialise it.
 */
#    define mhd_MUTEX_STATIC_DEFN_INIT(m) \
            static mhd_mutex m = mhd_MUTEX_INITIALISER_STAT
#  endif

/**
 * Destroy previously initialised mutex.
 * @param pmutex the pointer to the mutex
 * @return nonzero on success, zero otherwise
 */
#  if defined(mhd_MUTEX_KIND_PTHREAD)
#    define mhd_mutex_destroy(pmutex) (0 == pthread_mutex_destroy((pmutex)))
#  elif defined(mhd_MUTEX_KIND_W32_CS)
#    define mhd_mutex_destroy(pmutex) (DeleteCriticalSection((pmutex)), ! 0)
#  elif defined(mhd_MUTEX_KIND_LOCKRW)
#    define mhd_mutex_destroy(pmutex) mhd_lockrw_destroy((pmutex))
#  else
#    error Mutex implementation is missing
#  endif


/**
 * Acquire a lock on previously initialised mutex.
 * If the mutex was already locked by other thread, function blocks until
 * the mutex becomes available.
 * @param pmutex the pointer to the mutex
 * @return nonzero on success, zero otherwise
 */
#  if defined(mhd_MUTEX_KIND_PTHREAD)
#    define mhd_mutex_lock(pmutex) (0 == pthread_mutex_lock((pmutex)))
#  elif defined(mhd_MUTEX_KIND_W32_CS)
#    define mhd_mutex_lock(pmutex) (EnterCriticalSection((pmutex)), ! 0)
#  elif defined(mhd_MUTEX_KIND_LOCKRW)
#    define mhd_mutex_lock(pmutex) mhd_lockrw_w_lock((pmutex))
#  else
#    error Mutex implementation is missing
#  endif

/**
 * Unlock previously locked mutex.
 * @param pmutex the pointer to the mutex
 * @return nonzero on success, zero otherwise
 */
#  if defined(mhd_MUTEX_KIND_PTHREAD)
#    define mhd_mutex_unlock(pmutex) (0 == pthread_mutex_unlock((pmutex)))
#  elif defined(mhd_MUTEX_KIND_W32_CS)
#    define mhd_mutex_unlock(pmutex) (LeaveCriticalSection((pmutex)), ! 0)
#  elif defined(mhd_MUTEX_KIND_LOCKRW)
#    define mhd_mutex_unlock(pmutex) mhd_lockrw_w_unlock((pmutex))
#  else
#    error Mutex implementation is missing
#  endif

/**
 * Destroy previously initialised mutex and abort execution if error is
 * detected.
 * @param pmutex the pointer to the mutex
 */
#  define mhd_mutex_destroy_chk(pmutex) do {        \
            if (! mhd_mutex_destroy((pmutex)))       \
              MHD_PANIC ("Failed to destroy mutex."); \
          } while (0)

/**
 * Acquire a lock on previously initialised mutex.
 * If the mutex was already locked by other thread, function blocks until
 * the mutex becomes available.
 * If error is detected, execution is aborted.
 * @param pmutex the pointer to the mutex
 */
#  define mhd_mutex_lock_chk(pmutex) do {        \
            if (! mhd_mutex_lock((pmutex)))       \
              MHD_PANIC ("Failed to lock mutex."); \
          } while (0)

/**
 * Unlock previously locked mutex.
 * If error is detected, execution is aborted.
 * @param pmutex the pointer to the mutex
 */
#  define mhd_mutex_unlock_chk(pmutex) do {        \
            if (! mhd_mutex_unlock((pmutex)))       \
              MHD_PANIC ("Failed to unlock mutex."); \
          } while (0)

#else  /* ! MHD_SUPPORT_THREADS */

#  define mhd_mutex_init(ignored) (! 0)
#  define mhd_mutex_init_short(ignored) (! 0)
#  define mhd_MUTEX_INITIALISER_STAT /* empty */
#  define mhd_MUTEX_STATIC_DEFN_INIT(ignored) /* nothing */
#  define mhd_mutex_destroy(ignored) (! 0)
#  define mhd_mutex_destroy_chk(ignored) ((void) 0)
#  define mhd_mutex_lock(ignored) (! 0)
#  define mhd_mutex_lock_chk(ignored) ((void) 0)
#  define mhd_mutex_unlock(ignored) (! 0)
#  define mhd_mutex_unlock_chk(ignored) ((void) 0)

#endif /* ! MHD_SUPPORT_THREADS */

#endif /* ! MHD_LOCKS_H */
