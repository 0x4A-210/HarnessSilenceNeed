#!/bin/bash -eu
# OSS-Fuzz build script for libssh2

cd $SRC/libssh2
mkdir -p build && cd build
cmake .. -DCMAKE_BUILD_TYPE=Release \
         -DCMAKE_C_COMPILER=$CC \
         -DCMAKE_CXX_COMPILER=$CXX \
         -DCMAKE_C_FLAGS="$CFLAGS" \
         -DCMAKE_CXX_FLAGS="$CXXFLAGS"
make -j$(nproc) libssh2

cp $SRC/libssh2_fuzzer.c .
$CC $CFLAGS -I$SRC/libssh2/include \
    libssh2_fuzzer.c -o $OUT/libssh2_fuzzer \
    $LIB_FUZZING_ENGINE -L. -llibssh2
