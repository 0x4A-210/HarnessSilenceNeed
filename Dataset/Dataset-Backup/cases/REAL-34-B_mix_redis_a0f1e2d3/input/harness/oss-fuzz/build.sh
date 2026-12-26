#!/bin/bash -eu
cd $SRC/redis
./autogen.sh 2>/dev/null || true
./configure
make -j$(nproc)
$CC $CFLAGS -I. -Iinclude -Isrc \
    $SRC/redis_fuzzer.c -o $OUT/redis_fuzzer \
    -lFuzzingEngine -L. -lredis -Wl,-rpath .
