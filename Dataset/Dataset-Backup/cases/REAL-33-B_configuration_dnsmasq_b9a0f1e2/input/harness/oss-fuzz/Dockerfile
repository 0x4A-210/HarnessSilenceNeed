FROM gcr.io/oss-fuzz-base/base-builder
RUN apt-get update && apt-get install -y --no-install-recommends \
    cmake make autoconf automake libtool pkg-config
RUN git clone --depth 1 https://thekelleys.com/git/dnsmasq.git dnsmasq
WORKDIR dnsmasq
COPY build.sh dnsmasq_fuzzer.c $SRC/
