FROM gcr.io/oss-fuzz-base/base-builder
RUN apt-get update && apt-get install -y cmake make
RUN git clone --depth 1 https://github.com/facebook/zstd $SRC/zstd
COPY build.sh zstd_fuzzer.c $SRC/
WORKDIR $SRC
