#!/bin/bash -eu
# OSS-Fuzz build script for libevent

cd $SRC/libevent
mkdir -p build && cd build
cmake .. -DCMAKE_BUILD_TYPE=Release \
         -DCMAKE_C_COMPILER=$CC \
         -DCMAKE_CXX_COMPILER=$CXX \
         -DCMAKE_C_FLAGS="$CFLAGS" \
         -DCMAKE_CXX_FLAGS="$CXXFLAGS"
make -j$(nproc) libevent

cp $SRC/libevent_fuzzer.c .
$CC $CFLAGS -I$SRC/libevent/include \
    libevent_fuzzer.c -o $OUT/libevent_fuzzer \
    $LIB_FUZZING_ENGINE -L. -llibevent
