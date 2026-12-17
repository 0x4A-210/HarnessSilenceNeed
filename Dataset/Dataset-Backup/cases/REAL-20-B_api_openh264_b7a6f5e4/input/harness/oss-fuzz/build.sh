#!/bin/bash -eu
cd $SRC/openh264
mkdir build && cd build
cmake .. -DCMAKE_BUILD_TYPE=Release
make -j$(nproc)
cd ..
$CC $CFLAGS -I. -Iinclude -Isrc \
    $SRC/openh264_fuzzer.c -o $OUT/openh264_fuzzer \
    -lFuzzingEngine -L. -lopenh264 -Wl,-rpath .
