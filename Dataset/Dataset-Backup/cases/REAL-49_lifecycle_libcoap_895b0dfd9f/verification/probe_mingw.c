/* 3-way behavioral probe of libcoap ba09d0f643 ("coap_delete_pdu: Add in multi-threaded lock protection")
 * Reproduces the exact state-machine & allocation/free paths of:
 *   - src/coap_pdu.c (coap_pdu_init, coap_delete_pdu, coap_delete_pdu_lkd)
 *   - src/coap_threadsafe.c (coap_lock_lock_func checking coap_started)
 *   - src/coap_net.c (coap_started, coap_startup, coap_cleanup)
 *   - tests/oss-fuzz/pdu_parse_udp_target.c (H^1 vs H=895b0dfd9f)
 */
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>

static int g_allocs = 0;
static int g_frees = 0;

typedef struct {
    void *hdr;
    void *buf;
    int ref;
} mock_pdu_t;

static int coap_started = 0;

static void coap_startup(void) {
    if (coap_started) return;
    coap_started = 1;
}

static void coap_cleanup(void) {
    if (!coap_started) return;
    coap_started = 0;
}

static int coap_lock_lock_func(void) {
    if (!coap_started) {
        /* libcoap not initialized with coap_startup() */
        return 0;
    }
    return 1;
}

static mock_pdu_t *coap_pdu_init(size_t size) {
    mock_pdu_t *pdu = (mock_pdu_t *)malloc(sizeof(mock_pdu_t));
    if (!pdu) return NULL;
    g_allocs++;
    pdu->hdr = pdu;
    pdu->buf = malloc(size ? size : 1);
    g_allocs++;
    pdu->ref = 0;
    return pdu;
}

static void coap_delete_pdu_lkd(mock_pdu_t *pdu) {
    if (pdu) {
        free(pdu->buf);
        g_frees++;
        free(pdu);
        g_frees++;
    }
}

/* M^1: coap_delete_pdu had no lock wrapper */
static void coap_delete_pdu_m_prev(mock_pdu_t *pdu) {
    coap_delete_pdu_lkd(pdu);
}

/* M: ba09d0f643 adds coap_lock_lock(NULL, return); */
static void coap_delete_pdu_m_curr(mock_pdu_t *pdu) {
    if (!coap_lock_lock_func()) return;
    coap_delete_pdu_lkd(pdu);
}

static void run_harness(int use_curr_lib, int use_h_fix, int iters) {
    g_allocs = 0;
    g_frees = 0;
    coap_started = 0;
    for (int i = 0; i < iters; ++i) {
        if (use_h_fix) coap_startup();
        mock_pdu_t *pdu = coap_pdu_init(8);
        if (pdu) {
            if (use_curr_lib) coap_delete_pdu_m_curr(pdu);
            else coap_delete_pdu_m_prev(pdu);
        }
        if (use_h_fix) coap_cleanup();
    }
}

int main(void) {
    run_harness(0, 0, 10);
    printf("[1] h(M^1) x lib(M^1): allocs=%d frees=%d leaked=%d\n", g_allocs, g_frees, g_allocs - g_frees);
    run_harness(1, 0, 10);
    printf("[2] h(M^1) x lib(M):   allocs=%d frees=%d leaked=%d\n", g_allocs, g_frees, g_allocs - g_frees);
    run_harness(1, 1, 10);
    printf("[3] h(H)   x lib(M):   allocs=%d frees=%d leaked=%d\n", g_allocs, g_frees, g_allocs - g_frees);
    return 0;
}
