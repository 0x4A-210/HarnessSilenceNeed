#!/bin/bash -eu
# OSS-Fuzz build script for libjpeg-turbo

cd $SRC/libjpeg-turbo
mkdir -p build && cd build
cmake .. -DCMAKE_BUILD_TYPE=Release \
         -DCMAKE_C_COMPILER=$CC \
         -DCMAKE_CXX_COMPILER=$CXX \
         -DCMAKE_C_FLAGS="$CFLAGS" \
         -DCMAKE_CXX_FLAGS="$CXXFLAGS"
make -j$(nproc) libjpeg-turbo

cp $SRC/libjpeg-turbo_fuzzer.c .
$CC $CFLAGS -I$SRC/libjpeg-turbo/include \
    libjpeg-turbo_fuzzer.c -o $OUT/libjpeg-turbo_fuzzer \
    $LIB_FUZZING_ENGINE -L. -llibjpeg-turbo
