#!/bin/bash -eu
cd $SRC/xz
./autogen.sh 2>/dev/null || true
./configure
make -j$(nproc)
$CC $CFLAGS -I. -Iinclude -Isrc \
    $SRC/xz_fuzzer.c -o $OUT/xz_fuzzer \
    -lFuzzingEngine -L. -lxz -Wl,-rpath .
