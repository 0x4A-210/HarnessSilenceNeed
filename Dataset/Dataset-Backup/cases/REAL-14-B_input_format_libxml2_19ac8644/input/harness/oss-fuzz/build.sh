#!/bin/bash -eu
cd $SRC/libxml2
mkdir build && cd build
cmake .. -DCMAKE_BUILD_TYPE=Release
make -j$(nproc)
cd ..
$CC $CFLAGS -I. -Iinclude -Isrc \
    $SRC/libxml2_fuzzer.c -o $OUT/libxml2_fuzzer \
    -lFuzzingEngine -L. -llibxml2 -Wl,-rpath .
