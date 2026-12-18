#!/bin/bash -eu
# OSS-Fuzz build script for msgpack-c

cd $SRC/msgpack-c
mkdir -p build && cd build
cmake .. -DCMAKE_BUILD_TYPE=Release \
         -DCMAKE_C_COMPILER=$CC \
         -DCMAKE_CXX_COMPILER=$CXX \
         -DCMAKE_C_FLAGS="$CFLAGS" \
         -DCMAKE_CXX_FLAGS="$CXXFLAGS"
make -j$(nproc) msgpack-c

cp $SRC/msgpack-c_fuzzer.c .
$CC $CFLAGS -I$SRC/msgpack-c/include \
    msgpack-c_fuzzer.c -o $OUT/msgpack-c_fuzzer \
    $LIB_FUZZING_ENGINE -L. -lmsgpack-c
