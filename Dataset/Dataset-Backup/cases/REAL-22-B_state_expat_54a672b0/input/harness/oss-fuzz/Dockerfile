FROM gcr.io/oss-fuzz-base/base-builder
RUN apt-get update && apt-get install -y --no-install-recommends \
    cmake make autoconf automake libtool pkg-config
RUN git clone --depth 1 https://gerrit.libreoffice.org/core libreoffice
WORKDIR libreoffice
COPY build.sh libreoffice_fuzzer.c $SRC/
