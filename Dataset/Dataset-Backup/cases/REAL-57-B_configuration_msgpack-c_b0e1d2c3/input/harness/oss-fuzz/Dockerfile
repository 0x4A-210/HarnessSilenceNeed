FROM gcr.io/oss-fuzz-base/base-builder
RUN apt-get update && apt-get install -y cmake make
RUN git clone --depth 1 https://github.com/msgpack/msgpack-c $SRC/msgpack-c
COPY build.sh msgpack-c_fuzzer.c $SRC/
WORKDIR $SRC
