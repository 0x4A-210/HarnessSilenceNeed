FROM gcr.io/oss-fuzz-base/base-builder
RUN apt-get update && apt-get install -y cmake make
RUN git clone --depth 1 https://github.com/libgit2/libgit2 $SRC/libgit2
COPY build.sh libgit2_fuzzer.c $SRC/
WORKDIR $SRC
