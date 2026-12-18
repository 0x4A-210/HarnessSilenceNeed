#!/bin/bash -eu
# OSS-Fuzz build script for libarchive

cd $SRC/libarchive
mkdir -p build && cd build
cmake .. -DCMAKE_BUILD_TYPE=Release \
         -DCMAKE_C_COMPILER=$CC \
         -DCMAKE_CXX_COMPILER=$CXX \
         -DCMAKE_C_FLAGS="$CFLAGS" \
         -DCMAKE_CXX_FLAGS="$CXXFLAGS"
make -j$(nproc) libarchive

cp $SRC/libarchive_fuzzer.c .
$CC $CFLAGS -I$SRC/libarchive/include \
    libarchive_fuzzer.c -o $OUT/libarchive_fuzzer \
    $LIB_FUZZING_ENGINE -L. -llibarchive
