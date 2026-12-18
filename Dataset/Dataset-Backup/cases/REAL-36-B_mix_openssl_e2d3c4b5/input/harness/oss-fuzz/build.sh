#!/bin/bash -eu
cd $SRC/openssl
./autogen.sh 2>/dev/null || true
./configure
make -j$(nproc)
$CC $CFLAGS -I. -Iinclude -Isrc \
    $SRC/openssl_fuzzer.c -o $OUT/openssl_fuzzer \
    -lFuzzingEngine -L. -lopenssl -Wl,-rpath .
