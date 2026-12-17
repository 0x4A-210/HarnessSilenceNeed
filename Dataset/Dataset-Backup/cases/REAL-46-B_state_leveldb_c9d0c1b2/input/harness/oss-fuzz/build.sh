#!/bin/bash -eu
# OSS-Fuzz build script for leveldb

cd $SRC/leveldb
mkdir -p build && cd build
cmake .. -DCMAKE_BUILD_TYPE=Release \
         -DCMAKE_C_COMPILER=$CC \
         -DCMAKE_CXX_COMPILER=$CXX \
         -DCMAKE_C_FLAGS="$CFLAGS" \
         -DCMAKE_CXX_FLAGS="$CXXFLAGS"
make -j$(nproc) leveldb

cp $SRC/leveldb_fuzzer.c .
$CC $CFLAGS -I$SRC/leveldb/include \
    leveldb_fuzzer.c -o $OUT/leveldb_fuzzer \
    $LIB_FUZZING_ENGINE -L. -lleveldb
