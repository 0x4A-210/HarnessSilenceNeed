#!/bin/bash -eu
# OSS-Fuzz build script for json-c

cd $SRC/json-c
mkdir -p build && cd build
cmake .. -DCMAKE_BUILD_TYPE=Release \
         -DCMAKE_C_COMPILER=$CC \
         -DCMAKE_CXX_COMPILER=$CXX \
         -DCMAKE_C_FLAGS="$CFLAGS" \
         -DCMAKE_CXX_FLAGS="$CXXFLAGS"
make -j$(nproc) json-c

cp $SRC/json-c_fuzzer.c .
$CC $CFLAGS -I$SRC/json-c/include \
    json-c_fuzzer.c -o $OUT/json-c_fuzzer \
    $LIB_FUZZING_ENGINE -L. -ljson-c
