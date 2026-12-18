#!/bin/bash -eu
cd $SRC/harfbuzz
mkdir build && cd build
cmake .. -DCMAKE_BUILD_TYPE=Release
make -j$(nproc)
cd ..
$CC $CFLAGS -I. -Iinclude -Isrc \
    $SRC/harfbuzz_fuzzer.c -o $OUT/harfbuzz_fuzzer \
    -lFuzzingEngine -L. -lharfbuzz -Wl,-rpath .
