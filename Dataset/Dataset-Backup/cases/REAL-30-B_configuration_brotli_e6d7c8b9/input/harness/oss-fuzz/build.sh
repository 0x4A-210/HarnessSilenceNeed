#!/bin/bash -eu
cd $SRC/brotli
mkdir build && cd build
cmake .. -DCMAKE_BUILD_TYPE=Release
make -j$(nproc)
cd ..
$CC $CFLAGS -I. -Iinclude -Isrc \
    $SRC/brotli_fuzzer.c -o $OUT/brotli_fuzzer \
    -lFuzzingEngine -L. -lbrotli -Wl,-rpath .
