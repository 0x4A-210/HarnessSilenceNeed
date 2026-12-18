FROM gcr.io/oss-fuzz-base/base-builder
RUN apt-get update && apt-get install -y --no-install-recommends \
    cmake make autoconf automake libtool pkg-config
RUN git clone --depth 1 https://gitlab.gnome.org/GNOME/libxml2 libxml2
WORKDIR libxml2
COPY build.sh libxml2_fuzzer.c $SRC/
