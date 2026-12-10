#!/usr/bin/env bash
set -euo pipefail

WORK=/tmp/probe_libcoap_final
rm -rf "$WORK" && mkdir -p "$WORK"

cat <<'EOF' > "$WORK/driver.c"
#include <stdint.h>
#include <stddef.h>
#include <stdio.h>

extern int LLVMFuzzerTestOneInput(const uint8_t *data, size_t size);

__attribute__((noinline))
static void run_10(void) {
  const uint8_t pkt[8] = {0x40, 0x01, 0x12, 0x34, 0xbb, 'a', 'b', 'c'};
  for (int i = 0; i < 10; ++i) {
    LLVMFuzzerTestOneInput(pkt, sizeof(pkt));
  }
}

int main(void) {
  run_10();
  printf("probe completed 10 iterations\n");
  return 0;
}
EOF

build_coap() {
  local src="$1"
  local bdir="$2"
  mkdir -p "$bdir"
  cmake -S "$src" -B "$bdir" \
    -DCMAKE_C_COMPILER=clang \
    -DCMAKE_C_FLAGS="-fsanitize=address,leak -g -O1 -DCOAP_THREAD_SAFE=1" \
    -DBUILD_SHARED_LIBS=OFF \
    -DENABLE_DOCS=OFF \
    -DENABLE_EXAMPLES=OFF \
    -DENABLE_TESTS=OFF \
    -DENABLE_DTLS=OFF \
    -DENABLE_THREAD_SAFE=1 >/dev/null
  cmake --build "$bdir" -j4 --target coap-3 >/dev/null
}

cp -a /mnt/d/fuzz-work/probe_libcoap/m_parent "$WORK/src_prev"
cp -a /mnt/d/fuzz-work/probe_libcoap/m_curr "$WORK/src_curr"
build_coap "$WORK/src_prev" "$WORK/b_prev"
build_coap "$WORK/src_curr" "$WORK/b_curr"

CASE=/mnt/d/datasetwz/cases/explicit/introduced/lifecycle/WZ-34_lifecycle_libcoap_895b0dfd9f
H_OLD="$CASE/input/harness/pdu_parse_udp_target.c"
H_FIX=/mnt/d/fuzz-work/pdu_parse_udp_target_H.c

clang -fsanitize=address,leak -g -O1 -DCOAP_THREAD_SAFE=1 -I"$WORK/b_prev/include" -I"$WORK/src_prev/include" \
  "$H_OLD" "$WORK/driver.c" "$WORK/b_prev/libcoap-3.a" -lpthread -o "$WORK/probe_prev_old"
clang -fsanitize=address,leak -g -O1 -DCOAP_THREAD_SAFE=1 -I"$WORK/b_curr/include" -I"$WORK/src_curr/include" \
  "$H_OLD" "$WORK/driver.c" "$WORK/b_curr/libcoap-3.a" -lpthread -o "$WORK/probe_curr_old"
clang -fsanitize=address,leak -g -O1 -DCOAP_THREAD_SAFE=1 -I"$WORK/b_curr/include" -I"$WORK/src_curr/include" \
  "$H_FIX" "$WORK/driver.c" "$WORK/b_curr/libcoap-3.a" -lpthread -o "$WORK/probe_curr_fix"

export ASAN_OPTIONS="detect_leaks=1:halt_on_error=1"
OUT_TMP="$WORK/out.log"
: > "$OUT_TMP"
{
  echo "=== [1] h(M^1) x lib(M^1) [109842b833] ==="
  set +e
  "$WORK/probe_prev_old" 2>&1
  echo "exit_code=$?"

  echo ""
  echo "=== [2] h(M^1) x lib(M) [ba09d0f643] ==="
  "$WORK/probe_curr_old" 2>&1
  echo "exit_code=$?"

  echo ""
  echo "=== [3] h(H) x lib(M) [895b0dfd9f x ba09d0f643] ==="
  "$WORK/probe_curr_fix" 2>&1
  echo "exit_code=$?"
} > "$OUT_TMP"
cp "$OUT_TMP" "$CASE/verification/probe.log"
cat "$OUT_TMP"
rm -rf "$WORK"
