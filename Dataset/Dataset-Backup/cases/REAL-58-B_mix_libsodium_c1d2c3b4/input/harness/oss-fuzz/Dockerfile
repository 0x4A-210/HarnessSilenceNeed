FROM gcr.io/oss-fuzz-base/base-builder
RUN apt-get update && apt-get install -y cmake make
RUN git clone --depth 1 https://github.com/jedisct1/libsodium $SRC/libsodium
COPY build.sh libsodium_fuzzer.c $SRC/
WORKDIR $SRC
