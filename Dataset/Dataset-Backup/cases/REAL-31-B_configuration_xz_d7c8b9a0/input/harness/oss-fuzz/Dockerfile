FROM gcr.io/oss-fuzz-base/base-builder
RUN apt-get update && apt-get install -y --no-install-recommends \
    cmake make autoconf automake libtool pkg-config
RUN git clone --depth 1 https://git.tukaani.org/xz.git xz
WORKDIR xz
COPY build.sh xz_fuzzer.c $SRC/
