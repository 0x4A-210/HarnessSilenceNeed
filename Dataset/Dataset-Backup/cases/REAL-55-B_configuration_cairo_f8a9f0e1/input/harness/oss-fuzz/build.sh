#!/bin/bash -eu
# OSS-Fuzz build script for cairo

cd $SRC/cairo
mkdir -p build && cd build
cmake .. -DCMAKE_BUILD_TYPE=Release \
         -DCMAKE_C_COMPILER=$CC \
         -DCMAKE_CXX_COMPILER=$CXX \
         -DCMAKE_C_FLAGS="$CFLAGS" \
         -DCMAKE_CXX_FLAGS="$CXXFLAGS"
make -j$(nproc) cairo

cp $SRC/cairo_fuzzer.c .
$CC $CFLAGS -I$SRC/cairo/include \
    cairo_fuzzer.c -o $OUT/cairo_fuzzer \
    $LIB_FUZZING_ENGINE -L. -lcairo
