FROM gcr.io/oss-fuzz-base/base-builder
RUN apt-get update && apt-get install -y cmake make
RUN git clone --depth 1 https://github.com/google/leveldb $SRC/leveldb
COPY build.sh leveldb_fuzzer.c $SRC/
WORKDIR $SRC
