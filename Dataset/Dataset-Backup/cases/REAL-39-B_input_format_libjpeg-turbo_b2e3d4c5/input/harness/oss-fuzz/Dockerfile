FROM gcr.io/oss-fuzz-base/base-builder
RUN apt-get update && apt-get install -y cmake make
RUN git clone --depth 1 https://github.com/libjpeg-turbo/libjpeg-turbo $SRC/libjpeg-turbo
COPY build.sh libjpeg-turbo_fuzzer.c $SRC/
WORKDIR $SRC
