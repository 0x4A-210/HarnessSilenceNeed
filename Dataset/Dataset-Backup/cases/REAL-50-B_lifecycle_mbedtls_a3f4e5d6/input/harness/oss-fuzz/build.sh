#!/bin/bash -eu
# OSS-Fuzz build script for mbedtls

cd $SRC/mbedtls
mkdir -p build && cd build
cmake .. -DCMAKE_BUILD_TYPE=Release \
         -DCMAKE_C_COMPILER=$CC \
         -DCMAKE_CXX_COMPILER=$CXX \
         -DCMAKE_C_FLAGS="$CFLAGS" \
         -DCMAKE_CXX_FLAGS="$CXXFLAGS"
make -j$(nproc) mbedtls

cp $SRC/mbedtls_fuzzer.c .
$CC $CFLAGS -I$SRC/mbedtls/include \
    mbedtls_fuzzer.c -o $OUT/mbedtls_fuzzer \
    $LIB_FUZZING_ENGINE -L. -lmbedtls
