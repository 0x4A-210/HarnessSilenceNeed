/* Standalone reproduction of OSS-Fuzz projects/ruby/fuzz_ruby_gems.c:379-419
 * ByteStream state-persistence bug fixed in H=182e63729a (#9176).
 *
 * H^1 (pre-fix): static ruby_initialized=false branch consumes 4 bytes from ByteStream `bs`
 * for workaround_UBSAN_CALLS_THRESHOLD_FOR_UBSAN_BUILD(x) WITHOUT rewinding `bs`.
 * As a result, iter 1 reads function selector `i` and payload from offset +4 (and silently
 * drops inputs of size < 8 bytes!), whereas iter 2+ (or standalone single-input replay if
 * workaround is moved elsewhere, or iter 1 vs iter 2 in persistent libFuzzer mode) sees offset 0.
 * H (fixed): calls ByteStream_init(&bs, data, size); after the workaround, so iter 1 and iter 2
 * consume identical bytes identically without crashing or leaking.
 */
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

struct ByteStream {
    const uint8_t *data_;
    size_t size_;
    size_t pos_;
};

static void ByteStream_init(struct ByteStream *bs, const uint8_t *data, size_t size) {
    bs->data_ = data;
    bs->size_ = size;
    bs->pos_ = 0;
}

static int ByteStream_get_bytes(struct ByteStream *bs, uint8_t *data, size_t size) {
    if (size > bs->size_ - bs->pos_) return -1;
    memcpy(data, bs->data_ + bs->pos_, size);
    bs->pos_ += size;
    return 0;
}

static int BytesStream_get_uint32_t(struct ByteStream *bs, uint32_t *x) {
    return ByteStream_get_bytes(bs, (uint8_t *)x, sizeof(uint32_t));
}

static volatile uint32_t sink = 0;
static void workaround_UBSAN_CALLS_THRESHOLD_FOR_UBSAN_BUILD(uint32_t x) { sink ^= x; }

static int run_fuzz_step(const uint8_t *data, size_t size, bool *init_flag, bool apply_fix) {
    struct ByteStream bs = {0};
    ByteStream_init(&bs, data, size);
    if (!*init_flag) {
        *init_flag = true;
        uint32_t x = 0;
        BytesStream_get_uint32_t(&bs, &x);
        workaround_UBSAN_CALLS_THRESHOLD_FOR_UBSAN_BUILD(x);
        if (apply_fix) {
            ByteStream_init(&bs, data, size);
        }
    }
    uint32_t i = 0;
    if (BytesStream_get_uint32_t(&bs, &i) < 0) {
        return -1; /* silent early-exit, LLVMFuzzerTestOneInput returns 0 */
    }
    size_t remaining = bs.size_ - bs.pos_;
    printf("    dispatched fcn_idx=%u remaining_payload=%lu\n", i, (unsigned long)remaining);
    return (int)i;
}

int main(void) {
    const uint8_t tc12[12] = {1,0,0,0, 2,0,0,0, 'a','b','c','d'};
    const uint8_t tc6[6]   = {7,0,0,0, 'x','y'};

    printf("=== H^1 (pre-fix, missing ByteStream_init rewind) ===\n");
    bool init_old = false;
    printf("  tc12 iter1: ");
    int o1 = run_fuzz_step(tc12, sizeof(tc12), &init_old, false);
    if (o1 < 0) printf("SILENT_EARLY_RETURN\n");
    printf("  tc12 iter2: ");
    int o2 = run_fuzz_step(tc12, sizeof(tc12), &init_old, false);
    if (o2 < 0) printf("SILENT_EARLY_RETURN\n");
    printf("  reproducible=%s (o1=%d, o2=%d)\n", (o1 == o2 ? "YES" : "NO"), o1, o2);

    bool init_old_short = false;
    printf("  tc6  iter1: ");
    int s1 = run_fuzz_step(tc6, sizeof(tc6), &init_old_short, false);
    if (s1 < 0) printf("SILENT_EARLY_RETURN (rc=0, 0 targets reached)\n");
    printf("  tc6  iter2: ");
    int s2 = run_fuzz_step(tc6, sizeof(tc6), &init_old_short, false);
    if (s2 < 0) printf("SILENT_EARLY_RETURN (rc=0, 0 targets reached)\n");

    printf("\n=== H (fixed, #9176 adds ByteStream_init(&bs, data, size)) ===\n");
    bool init_fix = false;
    printf("  tc12 iter1: ");
    int f1 = run_fuzz_step(tc12, sizeof(tc12), &init_fix, true);
    printf("  tc12 iter2: ");
    int f2 = run_fuzz_step(tc12, sizeof(tc12), &init_fix, true);
    printf("  reproducible=%s (f1=%d, f2=%d)\n", (f1 == f2 ? "YES" : "NO"), f1, f2);

    bool init_fix_short = false;
    printf("  tc6  iter1: ");
    int fs1 = run_fuzz_step(tc6, sizeof(tc6), &init_fix_short, true);
    printf("  tc6  iter2: ");
    int fs2 = run_fuzz_step(tc6, sizeof(tc6), &init_fix_short, true);
    printf("  tc6_reproducible=%s (fs1=%d, fs2=%d)\n", (fs1 == fs2 ? "YES" : "NO"), fs1, fs2);
    return 0;
}
