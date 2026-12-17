#!/bin/bash -eu
cd $SRC/zlib
./autogen.sh 2>/dev/null || true
./configure
make -j$(nproc)
$CC $CFLAGS -I. -Iinclude -Isrc \
    $SRC/zlib_fuzzer.c -o $OUT/zlib_fuzzer \
    -lFuzzingEngine -L. -lzlib -Wl,-rpath .
