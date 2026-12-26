#!/bin/bash -eu
cd $SRC/nghttp2
mkdir build && cd build
cmake .. -DCMAKE_BUILD_TYPE=Release
make -j$(nproc)
cd ..
$CC $CFLAGS -I. -Iinclude -Isrc \
    $SRC/nghttp2_fuzzer.c -o $OUT/nghttp2_fuzzer \
    -lFuzzingEngine -L. -lnghttp2 -Wl,-rpath .
