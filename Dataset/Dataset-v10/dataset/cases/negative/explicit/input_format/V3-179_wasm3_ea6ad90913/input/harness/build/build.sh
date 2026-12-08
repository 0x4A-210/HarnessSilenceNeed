# custom recipe for wasm3: build libm3.a + the app_fuzz fuzzer (mirrors oss-fuzz build.sh)
cd $SRC/wasm3
mkdir -p build && cd build
cmake -DBUILD_WASI=none .. >/dev/null 2>&1
make -j2 >/dev/null 2>&1
cd $SRC/wasm3
$CC $CFLAGS -c platforms/app_fuzz/fuzzer.c -o fuzzer.o -I source
$CXX $CXXFLAGS $LIB_FUZZING_ENGINE -o $OUT/fuzzer fuzzer.o build/source/libm3.a
