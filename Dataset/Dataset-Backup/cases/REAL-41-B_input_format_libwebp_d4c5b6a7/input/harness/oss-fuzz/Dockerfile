FROM gcr.io/oss-fuzz-base/base-builder
RUN apt-get update && apt-get install -y cmake make
RUN git clone --depth 1 https://github.com/webmproject/libwebp $SRC/libwebp
COPY build.sh libwebp_fuzzer.c $SRC/
WORKDIR $SRC
