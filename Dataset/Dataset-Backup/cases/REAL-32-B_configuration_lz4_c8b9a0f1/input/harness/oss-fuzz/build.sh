#!/bin/bash -eu
cd $SRC/lz4
./autogen.sh 2>/dev/null || true
./configure
make -j$(nproc)
$CC $CFLAGS -I. -Iinclude -Isrc \
    $SRC/lz4_fuzzer.c -o $OUT/lz4_fuzzer \
    -lFuzzingEngine -L. -llz4 -Wl,-rpath .
