#!/bin/bash -eu
# OSS-Fuzz build script for libsodium

cd $SRC/libsodium
mkdir -p build && cd build
cmake .. -DCMAKE_BUILD_TYPE=Release \
         -DCMAKE_C_COMPILER=$CC \
         -DCMAKE_CXX_COMPILER=$CXX \
         -DCMAKE_C_FLAGS="$CFLAGS" \
         -DCMAKE_CXX_FLAGS="$CXXFLAGS"
make -j$(nproc) libsodium

cp $SRC/libsodium_fuzzer.c .
$CC $CFLAGS -I$SRC/libsodium/include \
    libsodium_fuzzer.c -o $OUT/libsodium_fuzzer \
    $LIB_FUZZING_ENGINE -L. -llibsodium
