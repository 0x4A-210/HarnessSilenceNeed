#!/bin/bash -eu
cd $SRC/libreoffice
./autogen.sh 2>/dev/null || true
./configure
make -j$(nproc)
$CC $CFLAGS -I. -Iinclude -Isrc \
    $SRC/libreoffice_fuzzer.c -o $OUT/libreoffice_fuzzer \
    -lFuzzingEngine -L. -llibreoffice -Wl,-rpath .
