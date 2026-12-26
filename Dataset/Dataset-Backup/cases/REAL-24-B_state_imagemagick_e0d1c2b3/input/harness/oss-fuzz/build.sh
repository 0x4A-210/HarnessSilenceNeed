#!/bin/bash -eu
cd $SRC/imagemagick
./autogen.sh 2>/dev/null || true
./configure
make -j$(nproc)
$CC $CFLAGS -I. -Iinclude -Isrc \
    $SRC/imagemagick_fuzzer.c -o $OUT/imagemagick_fuzzer \
    -lFuzzingEngine -L. -limagemagick -Wl,-rpath .
