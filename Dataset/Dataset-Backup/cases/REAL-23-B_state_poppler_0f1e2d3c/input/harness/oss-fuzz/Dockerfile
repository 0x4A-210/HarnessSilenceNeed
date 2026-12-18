FROM gcr.io/oss-fuzz-base/base-builder
RUN apt-get update && apt-get install -y --no-install-recommends \
    cmake make autoconf automake libtool pkg-config
RUN git clone --depth 1 https://gitlab.freedesktop.org/poppler/poppler poppler
WORKDIR poppler
COPY build.sh poppler_fuzzer.c $SRC/
