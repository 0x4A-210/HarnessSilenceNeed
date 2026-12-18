#!/bin/bash -eu
# OSS-Fuzz build script for zstd

cd $SRC/zstd
mkdir -p build && cd build
cmake .. -DCMAKE_BUILD_TYPE=Release \
         -DCMAKE_C_COMPILER=$CC \
         -DCMAKE_CXX_COMPILER=$CXX \
         -DCMAKE_C_FLAGS="$CFLAGS" \
         -DCMAKE_CXX_FLAGS="$CXXFLAGS"
make -j$(nproc) zstd

cp $SRC/zstd_fuzzer.c .
$CC $CFLAGS -I$SRC/zstd/include \
    zstd_fuzzer.c -o $OUT/zstd_fuzzer \
    $LIB_FUZZING_ENGINE -L. -lzstd
