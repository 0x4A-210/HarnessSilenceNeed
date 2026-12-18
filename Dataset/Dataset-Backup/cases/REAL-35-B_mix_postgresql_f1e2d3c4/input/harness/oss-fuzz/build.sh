#!/bin/bash -eu
cd $SRC/postgresql
./autogen.sh 2>/dev/null || true
./configure
make -j$(nproc)
$CC $CFLAGS -I. -Iinclude -Isrc \
    $SRC/postgresql_fuzzer.c -o $OUT/postgresql_fuzzer \
    -lFuzzingEngine -L. -lpostgresql -Wl,-rpath .
