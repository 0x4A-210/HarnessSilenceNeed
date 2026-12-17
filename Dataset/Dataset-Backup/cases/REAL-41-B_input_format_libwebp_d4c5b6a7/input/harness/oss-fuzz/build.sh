#!/bin/bash -eu
# OSS-Fuzz build script for libwebp

cd $SRC/libwebp
mkdir -p build && cd build
cmake .. -DCMAKE_BUILD_TYPE=Release \
         -DCMAKE_C_COMPILER=$CC \
         -DCMAKE_CXX_COMPILER=$CXX \
         -DCMAKE_C_FLAGS="$CFLAGS" \
         -DCMAKE_CXX_FLAGS="$CXXFLAGS"
make -j$(nproc) libwebp

cp $SRC/libwebp_fuzzer.c .
$CC $CFLAGS -I$SRC/libwebp/include \
    libwebp_fuzzer.c -o $OUT/libwebp_fuzzer \
    $LIB_FUZZING_ENGINE -L. -llibwebp
