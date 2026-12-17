FROM gcr.io/oss-fuzz-base/base-builder
RUN apt-get update && apt-get install -y cmake make
RUN git clone --depth 1 https://github.com/libssh2/libssh2 $SRC/libssh2
COPY build.sh libssh2_fuzzer.c $SRC/
WORKDIR $SRC
