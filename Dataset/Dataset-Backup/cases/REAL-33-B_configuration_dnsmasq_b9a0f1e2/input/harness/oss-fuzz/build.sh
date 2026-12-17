#!/bin/bash -eu
cd $SRC/dnsmasq
./autogen.sh 2>/dev/null || true
./configure
make -j$(nproc)
$CC $CFLAGS -I. -Iinclude -Isrc \
    $SRC/dnsmasq_fuzzer.c -o $OUT/dnsmasq_fuzzer \
    -lFuzzingEngine -L. -ldnsmasq -Wl,-rpath .
