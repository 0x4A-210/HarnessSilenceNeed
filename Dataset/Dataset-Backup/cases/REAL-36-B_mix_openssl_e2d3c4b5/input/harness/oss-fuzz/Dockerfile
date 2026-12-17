FROM gcr.io/oss-fuzz-base/base-builder
RUN apt-get update && apt-get install -y --no-install-recommends \
    cmake make autoconf automake libtool pkg-config
RUN git clone --depth 1 https://github.com/openssl/openssl openssl
WORKDIR openssl
COPY build.sh openssl_fuzzer.c $SRC/
