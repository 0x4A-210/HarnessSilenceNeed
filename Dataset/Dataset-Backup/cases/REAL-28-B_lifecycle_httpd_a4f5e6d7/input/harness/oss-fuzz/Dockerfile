FROM gcr.io/oss-fuzz-base/base-builder
RUN apt-get update && apt-get install -y --no-install-recommends \
    cmake make autoconf automake libtool pkg-config
RUN git clone --depth 1 https://github.com/apache/httpd httpd
WORKDIR httpd
COPY build.sh httpd_fuzzer.c $SRC/
