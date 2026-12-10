#include <stdint.h>
#include <stdbool.h>
#include <stdio.h>

#define FLOW_IPV4         (1U << 0)
#define FLOW_SGH_TOCLIENT (1U << 1)
#define FLOW_SGH_TOSERVER (1U << 2)
#define APP_LAYER_TX_INSPECTED_FLAG      (1ULL << 0)
#define APP_LAYER_TX_SKIP_INSPECT_FLAG   (1ULL << 1)

typedef struct {
    uint32_t flags;
    void *sgh_toserver;
    void *sgh_toclient;
} Flow;

/* Faithful extract of src/app-layer-parser.c AppLayerParserTransactionsCleanup()
 * at M^1 (d74bc774b7) vs M (d8ddef4c14) */
static int app_layer_parser_transactions_cleanup_sim(Flow *f, uint64_t detect_flags_ts, uint64_t detect_flags_tc) {
    bool tx_skipped = false;
    int tx_freed = 0;

#ifdef VERSION_M_PARENT
    if (f->sgh_toserver != NULL) {
        if (!(detect_flags_ts & (APP_LAYER_TX_INSPECTED_FLAG | APP_LAYER_TX_SKIP_INSPECT_FLAG)))
            tx_skipped = true;
    }
    if (f->sgh_toclient != NULL) {
        if (!(detect_flags_tc & (APP_LAYER_TX_INSPECTED_FLAG | APP_LAYER_TX_SKIP_INSPECT_FLAG)))
            tx_skipped = true;
    }
#else
    if (f->sgh_toserver != NULL || (f->flags & FLOW_SGH_TOSERVER) == 0) {
        if (!(detect_flags_ts & (APP_LAYER_TX_INSPECTED_FLAG | APP_LAYER_TX_SKIP_INSPECT_FLAG)))
            tx_skipped = true;
    }
    if (f->sgh_toclient != NULL || (f->flags & FLOW_SGH_TOCLIENT) == 0) {
        if (!(detect_flags_tc & (APP_LAYER_TX_INSPECTED_FLAG | APP_LAYER_TX_SKIP_INSPECT_FLAG)))
            tx_skipped = true;
    }
#endif

    if (tx_skipped) {
        return 0; /* goto next: StateTransactionFree() silently skipped */
    }
    tx_freed = 1; /* StateTransactionFree() reached */
    return tx_freed;
}

int main(void) {
    Flow f = { .flags = 0, .sgh_toserver = NULL, .sgh_toclient = NULL };
#ifdef HARNESS_FIXED
    f.flags |= FLOW_IPV4 | FLOW_SGH_TOCLIENT | FLOW_SGH_TOSERVER;
#else
    f.flags |= FLOW_IPV4;
#endif
    int freed = app_layer_parser_transactions_cleanup_sim(&f, 0, 0);
    printf("tx_cleanup_freed=%d harness_exit=0\n", freed);
    return 0;
}
