/* SPDX-License-Identifier: LGPL-2.1-or-later OR (GPL-2.0-or-later WITH eCos-exception-2.0) */
/*
  This file is part of GNU libmicrohttpd.
  Copyright (C) 2025 Evgeny Grin (Karlson2k)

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
 * @file src/mhd2/conn_timeout.c
 * @brief  The definitions of connection timeout handling functions
 * @author Karlson2k (Evgeny Grin)
 */

#include "mhd_sys_options.h"

#include "sys_bool_type.h"

#include "mhd_assert.h"

#include "mhd_mono_clock.h"

#include "mhd_dlinked_list.h"

#include "mhd_daemon.h"
#include "mhd_connection.h"

#include "daemon_logger.h"

#include "conn_timeout.h"

MHD_INTERNAL MHD_FN_PAR_NONNULL_ALL_ bool
mhd_conn_is_timeout_expired (struct MHD_Connection *restrict c)
{
  const uint_fast64_t timeout = c->timeout.milsec;
  uint_fast64_t now;
  uint_fast64_t since_actv;

  mhd_assert (! c->suspended);

  if (0 == timeout)
    return false;

  now = mhd_monotonic_msec_counter (); // TODO: Get and use timer value one time only per round
  since_actv = now - c->timeout.last_act;
  /* Keep the next lines in sync with #connection_get_wait() to avoid
   * undesired side-effects like busy-waiting. */
  if (timeout < since_actv)
  {
    const uint_fast64_t jump_back = c->timeout.last_act - now;
    if (jump_back < since_actv)
    {
      /* Very unlikely that it is more than quarter-million years pause.
       * More likely that system clock jumps back. */
      if (4000 >= jump_back)
      {
        c->timeout.last_act = now; /* Avoid repetitive messages.
                                   Warn: the order of connections sorted
                                   by timeout is not updated. */
        mhd_LOG_PRINT (c->daemon, MHD_SC_SYS_CLOCK_JUMP_BACK_CORRECTED, \
                       mhd_LOG_FMT ("Detected system clock %u " \
                                    "milliseconds jump back."),
                       (unsigned int) jump_back);
        return false;
      }
      mhd_LOG_PRINT (c->daemon, MHD_SC_SYS_CLOCK_JUMP_BACK_LARGE, \
                     mhd_LOG_FMT ("Detected too large system clock %" \
                                  PRIuFAST64 " milliseconds jump back"),
                     jump_back);
    }
    return true;
  }
  return false;
}


MHD_INTERNAL MHD_FN_PAR_NONNULL_ALL_ void
mhd_conn_init_activity_timeout (struct MHD_Connection *restrict c,
                                uint_fast32_t timeout)
{
  struct MHD_Daemon *const restrict d = c->daemon;

#if defined(MHD_SUPPORT_THREADS)
  mhd_assert (! mhd_D_HAS_WORKERS (d));
#endif /* MHD_SUPPORT_THREADS */

  mhd_assert (! c->suspended);

  c->timeout.milsec = timeout;

  if (0 != timeout)
    c->timeout.last_act = mhd_monotonic_msec_counter (); // TODO: Get and use time value one time per round

  if (mhd_D_HAS_THR_PER_CONN (d))
    return;

  if (timeout == d->conns.cfg.timeout_milsec)
    mhd_DLINKEDL_INS_FIRST_D (&(d->conns.def_timeout),
                              c,
                              timeout.tmout_list);
  else
    mhd_DLINKEDL_INS_FIRST_D (&(d->conns.cust_timeout),
                              c,
                              timeout.tmout_list);
}


MHD_INTERNAL
MHD_FN_PAR_NONNULL_ALL_ void
mhd_conn_deinit_activity_timeout (struct MHD_Connection *restrict c)
{
  struct MHD_Daemon *const restrict d = c->daemon;

#if defined(MHD_SUPPORT_THREADS)
  mhd_assert (! mhd_D_HAS_WORKERS (d));
#endif /* MHD_SUPPORT_THREADS */

  if (mhd_D_HAS_THR_PER_CONN (d))
    return;

  if (c->timeout.milsec == d->conns.cfg.timeout_milsec)
    mhd_DLINKEDL_DEL_D (&(d->conns.def_timeout),
                        c,
                        timeout.tmout_list);
  else
    mhd_DLINKEDL_DEL_D (&(d->conns.cust_timeout), \
                        c,
                        timeout.tmout_list);
}


MHD_INTERNAL MHD_FN_PAR_NONNULL_ALL_ void
mhd_conn_update_activity_mark (struct MHD_Connection *restrict c)
{
  struct MHD_Daemon *const restrict d = c->daemon;
#if defined(MHD_SUPPORT_THREADS)
  mhd_assert (! mhd_D_HAS_WORKERS (d));
#endif /* MHD_SUPPORT_THREADS */

  mhd_assert (! c->suspended);

  if (0 == c->timeout.milsec)
    return;  /* Skip update of activity for connections
               without timeout timer. */

  c->timeout.last_act = mhd_monotonic_msec_counter (); // TODO: Get and use time value one time per round
  if (mhd_D_HAS_THR_PER_CONN (d))
    return; /* each connection has personal timeout */

  if (c->timeout.milsec != d->conns.cfg.timeout_milsec)
    return; /* custom timeout, no need to move it in "normal" DLL */

  /* move connection to head of timeout list (by remove + add operation) */
  mhd_DLINKEDL_DEL_D (&(d->conns.def_timeout),
                      c,
                      timeout.tmout_list);
  mhd_DLINKEDL_INS_FIRST_D (&(d->conns.def_timeout),
                            c,
                            timeout.tmout_list);
}
