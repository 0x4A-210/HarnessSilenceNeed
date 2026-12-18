#!/bin/bash -eu
# OSS-Fuzz build script for lzo

cd $SRC/lzo
mkdir -p build && cd build
cmake .. -DCMAKE_BUILD_TYPE=Release \
         -DCMAKE_C_COMPILER=$CC \
         -DCMAKE_CXX_COMPILER=$CXX \
         -DCMAKE_C_FLAGS="$CFLAGS" \
         -DCMAKE_CXX_FLAGS="$CXXFLAGS"
make -j$(nproc) lzo

cp $SRC/lzo_fuzzer.c .
$CC $CFLAGS -I$SRC/lzo/include \
    lzo_fuzzer.c -o $OUT/lzo_fuzzer \
    $LIB_FUZZING_ENGINE -L. -llzo
