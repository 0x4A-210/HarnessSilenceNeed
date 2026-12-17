FROM gcr.io/oss-fuzz-base/base-builder
RUN apt-get update && apt-get install -y --no-install-recommends \
    cmake make autoconf automake libtool pkg-config
RUN git clone --depth 1 https://github.com/nghttp2/nghttp2 nghttp2
WORKDIR nghttp2
COPY build.sh nghttp2_fuzzer.c $SRC/
