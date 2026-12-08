#!/bin/bash -eu
# oss-fuzz projects/libpng/Dockerfile copies libpng/contrib/oss-fuzz/build.sh into $SRC.
# That script hard-codes "-lFuzzingEngine", which the OSS-Fuzz base image provides;
# rewrite it to use the engine flag handed to us by the harness builder.
sed "s/-lFuzzingEngine/\$LIB_FUZZING_ENGINE/g" \
    "$SRC/libpng/contrib/oss-fuzz/build.sh" > "$SRC/build_libpng.sh"
exec bash "$SRC/build_libpng.sh"
