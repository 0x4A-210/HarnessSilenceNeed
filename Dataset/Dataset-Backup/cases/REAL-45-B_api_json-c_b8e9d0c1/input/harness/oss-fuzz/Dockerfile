FROM gcr.io/oss-fuzz-base/base-builder
RUN apt-get update && apt-get install -y cmake make
RUN git clone --depth 1 https://github.com/json-c/json-c $SRC/json-c
COPY build.sh json-c_fuzzer.c $SRC/
WORKDIR $SRC
