#!/bin/bash
# WZ-20 探针：链接已构建的 libmicrohttpd2，对比「旧路径 vs 参考修复路径」的启动/监听命中数
set -u
SRC=/tmp/mhd2src
OUT=/mnt/d/fuzz-work/wz/wz20_probe_bin
CASE=/mnt/d/datasetwz/cases/silent/preexisting/mix/WZ-20_mix_libmicrohttpd2_9c0f1229b7

if [ ! -f "$SRC/src/mhd2/.libs/libmicrohttpd2.so.0.0.0" ]; then
  echo "NO_LIB: 先运行 wz20_build2.sh"
  exit 2
fi

echo "=== compile ==="
gcc -O0 -g -Wall -o "$OUT" "$CASE/verification/probe.c" \
  -I"$SRC/src/include" \
  -I"$SRC/src/incl_priv" \
  -I"$SRC/src/incl_priv/config" \
  -L"$SRC/src/mhd2/.libs" -lmicrohttpd2 \
  -Wl,-rpath,"$SRC/src/mhd2/.libs" \
  -lpthread
echo "CC_RC=$?"
[ -x "$OUT" ] || { echo "COMPILE_FAILED"; exit 3; }

echo "=== run ==="
"$OUT"
echo "RUN_RC=$?"
echo "PROBE_DONE"
