#!/bin/bash -eu
cd $SRC/ninja
mkdir build && cd build
cmake .. -DCMAKE_BUILD_TYPE=Release
make -j$(nproc)
cd ..
$CC $CFLAGS -I. -Iinclude -Isrc \
    $SRC/ninja_fuzzer.c -o $OUT/ninja_fuzzer \
    -lFuzzingEngine -L. -lninja -Wl,-rpath .
