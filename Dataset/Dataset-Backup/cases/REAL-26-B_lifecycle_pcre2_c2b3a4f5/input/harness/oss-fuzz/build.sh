#!/bin/bash -eu
cd $SRC/pcre2
mkdir build && cd build
cmake .. -DCMAKE_BUILD_TYPE=Release
make -j$(nproc)
cd ..
$CC $CFLAGS -I. -Iinclude -Isrc \
    $SRC/pcre2_fuzzer.c -o $OUT/pcre2_fuzzer \
    -lFuzzingEngine -L. -lpcre2 -Wl,-rpath .
