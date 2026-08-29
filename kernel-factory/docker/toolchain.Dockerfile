# Reproducible riscv64 toolchain for the kernel factory.
#
# Build:  docker build -f kernel-factory/docker/toolchain.Dockerfile -t rvfoundry-toolchain:local .
# Run:    docker run --rm -v "$PWD":/work rvfoundry-toolchain:local bash -c "cd /work && ..."
#
# Provides:
#   - riscv64-linux-gnu-gcc (cross compiler, RVV 1.0 intrinsics)
#   - qemu-riscv64 (user-mode execution with RVV)
#   - python3 (gate runner)

FROM debian:trixie

RUN apt-get update && apt-get install -y --no-install-recommends \
        gcc-riscv64-linux-gnu \
        qemu-user \
        python3 \
        ca-certificates \
    && rm -rf /var/lib/apt/lists/*
