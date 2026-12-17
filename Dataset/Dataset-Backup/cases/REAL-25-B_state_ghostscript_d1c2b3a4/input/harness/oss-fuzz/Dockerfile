FROM gcr.io/oss-fuzz-base/base-builder
RUN apt-get update && apt-get install -y --no-install-recommends \
    cmake make autoconf automake libtool pkg-config
RUN git clone --depth 1 https://git.ghostscript.com/ghostpdl.git ghostscript
WORKDIR ghostscript
COPY build.sh ghostscript_fuzzer.c $SRC/
