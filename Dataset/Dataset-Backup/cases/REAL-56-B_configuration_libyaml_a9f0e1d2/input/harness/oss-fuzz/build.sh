#!/bin/bash -eu
# OSS-Fuzz build script for libyaml

cd $SRC/libyaml
mkdir -p build && cd build
cmake .. -DCMAKE_BUILD_TYPE=Release \
         -DCMAKE_C_COMPILER=$CC \
         -DCMAKE_CXX_COMPILER=$CXX \
         -DCMAKE_C_FLAGS="$CFLAGS" \
         -DCMAKE_CXX_FLAGS="$CXXFLAGS"
make -j$(nproc) libyaml

cp $SRC/libyaml_fuzzer.c .
$CC $CFLAGS -I$SRC/libyaml/include \
    libyaml_fuzzer.c -o $OUT/libyaml_fuzzer \
    $LIB_FUZZING_ENGINE -L. -llibyaml
