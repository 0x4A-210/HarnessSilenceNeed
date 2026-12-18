#!/bin/bash -eu
cd $SRC/protobuf
mkdir build && cd build
cmake .. -DCMAKE_BUILD_TYPE=Release
make -j$(nproc)
cd ..
$CC $CFLAGS -I. -Iinclude -Isrc \
    $SRC/protobuf_fuzzer.c -o $OUT/protobuf_fuzzer \
    -lFuzzingEngine -L. -lprotobuf -Wl,-rpath .
