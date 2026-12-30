# Public build dependencies only. No checkout, source files or secrets in layers.
FROM ubuntu:24.04@sha256:541f4bc68ba6724c7bbf055e3f8e9fd1be134f690a5521a22e7904249ed82f09
ENV LANG=C.UTF-8 LC_ALL=C.UTF-8
RUN apt-get -o Acquire::Retries=3 update && \
    DEBIAN_FRONTEND=noninteractive apt-get -o Acquire::Retries=3 install -y --no-install-recommends \
    build-essential bc bison flex libssl-dev libelf-dev unzip rsync cpio file wget python3-dev swig \
    libgnutls28-dev qemu-user gcc-aarch64-linux-gnu libc6-dev-arm64-cross ca-certificates git curl \
    locales python3 python3-venv openssl gawk perl patch gzip bzip2 xz-utils diffutils findutils \
    tar sed libncurses-dev gettext texinfo pkg-config zstd lz4 zip liblz4-dev python3-setuptools \
    libyaml-dev device-tree-compiler libgmp-dev libmpc-dev libmpfr-dev libglib2.0-dev libexpat1-dev \
    libarchive-tools libtool autoconf automake cmake bash && \
    rm -rf /var/lib/apt/lists/*
WORKDIR /work
