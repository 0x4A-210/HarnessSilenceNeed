#!/bin/bash -eu
cd $SRC/ghostscript
./autogen.sh 2>/dev/null || true
./configure
make -j$(nproc)
$CC $CFLAGS -I. -Iinclude -Isrc \
    $SRC/ghostscript_fuzzer.c -o $OUT/ghostscript_fuzzer \
    -lFuzzingEngine -L. -lghostscript -Wl,-rpath .
