#!/bin/bash -eu
# OSS-Fuzz build script for libtiff

cd $SRC/libtiff
mkdir -p build && cd build
cmake .. -DCMAKE_BUILD_TYPE=Release \
         -DCMAKE_C_COMPILER=$CC \
         -DCMAKE_CXX_COMPILER=$CXX \
         -DCMAKE_C_FLAGS="$CFLAGS" \
         -DCMAKE_CXX_FLAGS="$CXXFLAGS"
make -j$(nproc) libtiff

cp $SRC/libtiff_fuzzer.c .
$CC $CFLAGS -I$SRC/libtiff/include \
    libtiff_fuzzer.c -o $OUT/libtiff_fuzzer \
    $LIB_FUZZING_ENGINE -L. -llibtiff
