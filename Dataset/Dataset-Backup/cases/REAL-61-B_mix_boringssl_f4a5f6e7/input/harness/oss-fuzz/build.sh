#!/bin/bash -eu
# OSS-Fuzz build script for boringssl

cd $SRC/boringssl
mkdir -p build && cd build
cmake .. -DCMAKE_BUILD_TYPE=Release \
         -DCMAKE_C_COMPILER=$CC \
         -DCMAKE_CXX_COMPILER=$CXX \
         -DCMAKE_C_FLAGS="$CFLAGS" \
         -DCMAKE_CXX_FLAGS="$CXXFLAGS"
make -j$(nproc) boringssl

cp $SRC/boringssl_fuzzer.c .
$CC $CFLAGS -I$SRC/boringssl/include \
    boringssl_fuzzer.c -o $OUT/boringssl_fuzzer \
    $LIB_FUZZING_ENGINE -L. -lboringssl
