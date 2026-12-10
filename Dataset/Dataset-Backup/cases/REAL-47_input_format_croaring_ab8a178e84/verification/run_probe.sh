#!/usr/bin/env bash
set -euo pipefail
# Reproduce WZ-32 (CRoaring, explicit / preexisting / input_format) Level A probe in WSL:
# Requires CRoaring checkout at M^1 (11b1ddb3c4) and M (18bcee8a5b) plus OSS-Fuzz H^1 & H harnesses.
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
CASE_DIR="$(dirname "$SCRIPT_DIR")"
WORK=/tmp/probe_wz32_croaring
rm -rf "$WORK" && mkdir -p "$WORK"

cat <<'EOF' > "$WORK/driver.cpp"
#include <cstdint>
#include <cstddef>
#include <cstdio>
#include <vector>

extern "C" int LLVMFuzzerTestOneInput(const uint8_t *data, size_t size);

int main() {
  for (int side = 0; side < 2; ++side) {
    std::vector<uint8_t> buf(4096, 0);
    size_t off = (side == 0) ? 80 : 84;
    buf[off + 0] = 0xff;
    buf[off + 1] = 0xff;
    buf[off + 2] = 0xff;
    buf[off + 3] = 0x7f; // 0x7fffffff -> 2^31 ints (~8 GiB in toUint32Array buffer)
    printf("Testing Buffer %c (offset %zu = 0x7fffffff)...\n", 'A' + side, off);
    fflush(stdout);
    int rc = LLVMFuzzerTestOneInput(buf.data(), buf.size());
    printf("Buffer %c completed cleanly rc=%d\n", 'A' + side, rc);
  }
  return 0;
}
EOF
echo "Use M^1=11b1ddb3c4, M=18bcee8a5b, H^1=input/harness/croaring_fuzzer_cc.cc, H=patched via verification/harness_fix.diff"
