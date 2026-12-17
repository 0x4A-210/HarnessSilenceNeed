FROM gcr.io/oss-fuzz-base/base-builder
RUN apt-get update && apt-get install -y cmake make
RUN git clone --depth 1 https://github.com/yaml/libyaml $SRC/libyaml
COPY build.sh libyaml_fuzzer.c $SRC/
WORKDIR $SRC
