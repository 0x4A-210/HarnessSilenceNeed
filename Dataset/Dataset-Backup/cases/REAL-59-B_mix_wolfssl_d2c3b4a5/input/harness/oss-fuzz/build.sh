#!/bin/bash -eu
# OSS-Fuzz build script for wolfssl

cd $SRC/wolfssl
mkdir -p build && cd build
cmake .. -DCMAKE_BUILD_TYPE=Release \
         -DCMAKE_C_COMPILER=$CC \
         -DCMAKE_CXX_COMPILER=$CXX \
         -DCMAKE_C_FLAGS="$CFLAGS" \
         -DCMAKE_CXX_FLAGS="$CXXFLAGS"
make -j$(nproc) wolfssl

cp $SRC/wolfssl_fuzzer.c .
$CC $CFLAGS -I$SRC/wolfssl/include \
    wolfssl_fuzzer.c -o $OUT/wolfssl_fuzzer \
    $LIB_FUZZING_ENGINE -L. -lwolfssl
