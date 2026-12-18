#!/bin/bash -eu
cd $SRC/sqlite
./autogen.sh 2>/dev/null || true
./configure
make -j$(nproc)
$CC $CFLAGS -I. -Iinclude -Isrc \
    $SRC/sqlite_fuzzer.c -o $OUT/sqlite_fuzzer \
    -lFuzzingEngine -L. -lsqlite -Wl,-rpath .
