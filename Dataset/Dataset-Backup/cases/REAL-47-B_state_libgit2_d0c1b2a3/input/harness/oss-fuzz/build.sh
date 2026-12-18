#!/bin/bash -eu
# OSS-Fuzz build script for libgit2

cd $SRC/libgit2
mkdir -p build && cd build
cmake .. -DCMAKE_BUILD_TYPE=Release \
         -DCMAKE_C_COMPILER=$CC \
         -DCMAKE_CXX_COMPILER=$CXX \
         -DCMAKE_C_FLAGS="$CFLAGS" \
         -DCMAKE_CXX_FLAGS="$CXXFLAGS"
make -j$(nproc) libgit2

cp $SRC/libgit2_fuzzer.c .
$CC $CFLAGS -I$SRC/libgit2/include \
    libgit2_fuzzer.c -o $OUT/libgit2_fuzzer \
    $LIB_FUZZING_ENGINE -L. -llibgit2
