#!/bin/bash -eu
cd $SRC/httpd
./autogen.sh 2>/dev/null || true
./configure
make -j$(nproc)
$CC $CFLAGS -I. -Iinclude -Isrc \
    $SRC/httpd_fuzzer.c -o $OUT/httpd_fuzzer \
    -lFuzzingEngine -L. -lhttpd -Wl,-rpath .
