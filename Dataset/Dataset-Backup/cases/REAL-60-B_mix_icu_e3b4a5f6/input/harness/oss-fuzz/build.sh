#!/bin/bash -eu
# OSS-Fuzz build script for icu

cd $SRC/icu
mkdir -p build && cd build
cmake .. -DCMAKE_BUILD_TYPE=Release \
         -DCMAKE_C_COMPILER=$CC \
         -DCMAKE_CXX_COMPILER=$CXX \
         -DCMAKE_C_FLAGS="$CFLAGS" \
         -DCMAKE_CXX_FLAGS="$CXXFLAGS"
make -j$(nproc) icu

cp $SRC/icu_fuzzer.c .
$CC $CFLAGS -I$SRC/icu/include \
    icu_fuzzer.c -o $OUT/icu_fuzzer \
    $LIB_FUZZING_ENGINE -L. -licu
