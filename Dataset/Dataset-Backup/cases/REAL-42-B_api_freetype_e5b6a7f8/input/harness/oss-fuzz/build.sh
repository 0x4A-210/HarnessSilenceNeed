#!/bin/bash -eu
# OSS-Fuzz build script for freetype

cd $SRC/freetype
mkdir -p build && cd build
cmake .. -DCMAKE_BUILD_TYPE=Release \
         -DCMAKE_C_COMPILER=$CC \
         -DCMAKE_CXX_COMPILER=$CXX \
         -DCMAKE_C_FLAGS="$CFLAGS" \
         -DCMAKE_CXX_FLAGS="$CXXFLAGS"
make -j$(nproc) freetype

cp $SRC/freetype_fuzzer.c .
$CC $CFLAGS -I$SRC/freetype/include \
    freetype_fuzzer.c -o $OUT/freetype_fuzzer \
    $LIB_FUZZING_ENGINE -L. -lfreetype
