#!/bin/bash -eu
# OSS-Fuzz build script for ffmpeg

cd $SRC/ffmpeg
mkdir -p build && cd build
cmake .. -DCMAKE_BUILD_TYPE=Release \
         -DCMAKE_C_COMPILER=$CC \
         -DCMAKE_CXX_COMPILER=$CXX \
         -DCMAKE_C_FLAGS="$CFLAGS" \
         -DCMAKE_CXX_FLAGS="$CXXFLAGS"
make -j$(nproc) ffmpeg

cp $SRC/ffmpeg_fuzzer.c .
$CC $CFLAGS -I$SRC/ffmpeg/include \
    ffmpeg_fuzzer.c -o $OUT/ffmpeg_fuzzer \
    $LIB_FUZZING_ENGINE -L. -lffmpeg
