#!/bin/sh
# Build the blas1 A/B bench natively on a RISC-V board.
# Run from the directory containing the kernel sources.
set -e

gcc -O3 -std=c11 -march=rv64gc -mabi=lp64d -c axpy_scalar.c -o axpy_scalar.o
gcc -O3 -std=c11 -march=rv64gc -mabi=lp64d -c dot_scalar.c -o dot_scalar.o
gcc -O3 -std=c11 -march=rv64gcv -mabi=lp64d -c axpy_rvv.c -o axpy_rvv.o
gcc -O3 -std=c11 -march=rv64gcv -mabi=lp64d -c dot_rvv.c -o dot_rvv.o
gcc -O3 -lm driver.c axpy_scalar.o axpy_rvv.o dot_scalar.o dot_rvv.o -o kernel_bench

echo "built: $(pwd)/kernel_bench"
