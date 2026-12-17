#!/bin/bash -eu
cd $SRC/libpng
mkdir build && cd build
cmake .. -DCMAKE_BUILD_TYPE=Release
make -j$(nproc)
cd ..
$CC $CFLAGS -I. -Iinclude -Isrc \
    $SRC/libpng_fuzzer.c -o $OUT/libpng_fuzzer \
    -lFuzzingEngine -L. -llibpng -Wl,-rpath .
