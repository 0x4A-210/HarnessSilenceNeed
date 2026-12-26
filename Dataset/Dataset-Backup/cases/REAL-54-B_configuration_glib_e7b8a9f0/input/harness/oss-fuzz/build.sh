#!/bin/bash -eu
# OSS-Fuzz build script for glib

cd $SRC/glib
mkdir -p build && cd build
cmake .. -DCMAKE_BUILD_TYPE=Release \
         -DCMAKE_C_COMPILER=$CC \
         -DCMAKE_CXX_COMPILER=$CXX \
         -DCMAKE_C_FLAGS="$CFLAGS" \
         -DCMAKE_CXX_FLAGS="$CXXFLAGS"
make -j$(nproc) glib

cp $SRC/glib_fuzzer.c .
$CC $CFLAGS -I$SRC/glib/include \
    glib_fuzzer.c -o $OUT/glib_fuzzer \
    $LIB_FUZZING_ENGINE -L. -lglib
