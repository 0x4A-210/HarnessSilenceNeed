#!/bin/bash -eu
cd $SRC/poppler
mkdir build && cd build
cmake .. -DCMAKE_BUILD_TYPE=Release
make -j$(nproc)
cd ..
$CC $CFLAGS -I. -Iinclude -Isrc \
    $SRC/poppler_fuzzer.c -o $OUT/poppler_fuzzer \
    -lFuzzingEngine -L. -lpoppler -Wl,-rpath .
