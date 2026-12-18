#!/bin/bash -eu
cd $SRC/curl
mkdir build && cd build
cmake .. -DCMAKE_BUILD_TYPE=Release
make -j$(nproc)
cd ..
$CC $CFLAGS -I. -Iinclude -Isrc \
    $SRC/curl_fuzzer.c -o $OUT/curl_fuzzer \
    -lFuzzingEngine -L. -lcurl -Wl,-rpath .
