#!/bin/bash
# WZ-21 verification: does the oss-fuzz `fixed` variant still exercise the
# 16-bit fixed-point paths of libopus?
#
# 两个构建只差一个 configure 参数：
#   old   : --enable-fixed-point --enable-check-asm                      （= oss-fuzz build.sh 现状）
#   fixed : --enable-fixed-point --enable-check-asm --disable-fixed-res24（= 参考修复）
#
# 用法：SRC=<M 提交的 opus 源码树> bash probe.sh
set -u
SRC="${SRC:-/mnt/d/fuzz-work/wz/opusM_tree}"
W="${W:-/tmp/wz21}"
P="$(cd "$(dirname "$0")" && pwd)"

build() {
  name="$1"; shift
  rm -rf "$W/$name"
  cp -a "$SRC" "$W/$name" || return 1
  ( cd "$W/$name" \
    && autoreconf -isf > "$P/${name}_autogen.log" 2>&1 \
    && ./configure "$@" > "$P/${name}_configure.log" 2>&1 \
    && make -j8 > "$P/${name}_make.log" 2>&1 ) || { echo "BUILD FAIL $name"; return 1; }
}

mkdir -p "$W"
echo "== build old   (as oss-fuzz build.sh does it) =="
build old   --enable-fixed-point --enable-check-asm || exit 1
echo "== build fixed (reference fix) =="
build fixed --enable-fixed-point --enable-check-asm --disable-fixed-res24 || exit 1

GOLDEN=dd63d1a1     # 16 位定点路径下 probe 的 stream_fnv
MISS=0
HIT=0

# check <name> <build> <label> <expected> <actual>
check() {
  if [ "$4" = "$5" ]; then
    printf '  %-10s %-34s HIT  (%s)\n' "$1" "$3" "$5"; HIT=$((HIT+1))
  else
    printf '  %-10s %-34s MISS (got %s, want %s)\n' "$1" "$3" "$5" "$4"; MISS=$((MISS+1))
  fi
}

for v in old fixed; do
  HIT=0; MISS=0
  gcc -O2 "$P/probe.c" -I"$W/$v" -I"$W/$v/include" -I"$W/$v/celt" \
      -o "$W/${v}_probe" "$W/$v/.libs/libopus.a" -lm 2> "$P/${v}_probe_build.log" \
      || { echo "PROBE COMPILE FAIL $v"; exit 1; }
  "$W/${v}_probe" > "$P/${v}_probe.out" 2>&1
  depth=$(sed -n 's/^MAX_ENCODING_DEPTH=//p' "$P/${v}_probe.out")
  res=$(sed -n 's/^sizeof_opus_res=//p' "$P/${v}_probe.out")
  shift_=$(sed -n 's/^RES_SHIFT=//p' "$P/${v}_probe.out")
  fnv=$(sed -n 's/^stream_fnv=//p' "$P/${v}_probe.out")
  refs=$(nm -A "$W/$v/.libs/libopus.a" 2>/dev/null | grep 'opus_encoder\.o' | grep -c 'U silk_biquad_alt_stride')
  echo
  echo "== $v =="
  grep -n "ENABLE_RES24" "$W/$v/config.h" | sed 's/^/  config.h:/'
  check "$v" "$v" "MAX_ENCODING_DEPTH == 16"     16           "$depth"
  check "$v" "$v" "sizeof(opus_res) == 2"        2            "$res"
  check "$v" "$v" "RES_SHIFT == 0"               0            "$shift_"
  check "$v" "$v" "stream_fnv == 16-bit golden"  "$GOLDEN"    "$fnv"
  check "$v" "$v" "opus_encoder.o -> biquad_alt" 1            "$([ "$refs" -ge 1 ] && echo 1 || echo 0)"
  echo "  -> $v: HIT=$HIT MISS=$MISS"
done
