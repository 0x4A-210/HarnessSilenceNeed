#!/bin/bash -eu
# OSS-Fuzz build script for jansson

cd $SRC/jansson
mkdir -p build && cd build
cmake .. -DCMAKE_BUILD_TYPE=Release \
         -DCMAKE_C_COMPILER=$CC \
         -DCMAKE_CXX_COMPILER=$CXX \
         -DCMAKE_C_FLAGS="$CFLAGS" \
         -DCMAKE_CXX_FLAGS="$CXXFLAGS"
make -j$(nproc) jansson

cp $SRC/jansson_fuzzer.c .
$CC $CFLAGS -I$SRC/jansson/include \
    jansson_fuzzer.c -o $OUT/jansson_fuzzer \
    $LIB_FUZZING_ENGINE -L. -ljansson
