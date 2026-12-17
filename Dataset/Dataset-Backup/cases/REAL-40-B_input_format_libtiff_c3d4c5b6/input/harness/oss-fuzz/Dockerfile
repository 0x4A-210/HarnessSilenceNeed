FROM gcr.io/oss-fuzz-base/base-builder
RUN apt-get update && apt-get install -y cmake make
RUN git clone --depth 1 https://github.com/libsdl-org/libtiff $SRC/libtiff
COPY build.sh libtiff_fuzzer.c $SRC/
WORKDIR $SRC
