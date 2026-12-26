FROM gcr.io/oss-fuzz-base/base-builder
RUN apt-get update && apt-get install -y --no-install-recommends \
    cmake make autoconf automake libtool pkg-config
RUN git clone --depth 1 https://github.com/cisco/openh264 openh264
WORKDIR openh264
COPY build.sh openh264_fuzzer.c $SRC/
