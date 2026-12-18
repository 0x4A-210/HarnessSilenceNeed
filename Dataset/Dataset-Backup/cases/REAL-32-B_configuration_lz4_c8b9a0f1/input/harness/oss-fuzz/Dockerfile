FROM gcr.io/oss-fuzz-base/base-builder
RUN apt-get update && apt-get install -y --no-install-recommends \
    cmake make autoconf automake libtool pkg-config
RUN git clone --depth 1 https://github.com/lz4/lz4 lz4
WORKDIR lz4
COPY build.sh lz4_fuzzer.c $SRC/
