FROM gcr.io/oss-fuzz-base/base-builder
RUN apt-get update && apt-get install -y cmake make
RUN git clone --depth 1 https://github.com/Mbed-TLS/mbedtls $SRC/mbedtls
COPY build.sh mbedtls_fuzzer.c $SRC/
WORKDIR $SRC
