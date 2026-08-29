/* RVV implementation of y = a*x + y.
 * VLEN-agnostic: vsetvlmax probes the hardware vector length at runtime,
 * so the same binary runs on VLEN 128 (SG2044), 256 (X60), 1024 (K3). */
#include <riscv_vector.h>
#include <stddef.h>

#include "blas1.h"

void axpy_rvv(size_t n, double a, const double *x, double *y) {
    size_t vlmax = __riscv_vsetvlmax_e64m1();
    for (size_t i = 0; i < n; i += vlmax) {
        size_t vl = __riscv_vsetvl_e64m1(n - i);
        vfloat64m1_t xv = __riscv_vle64_v_f64m1(x + i, vl);
        vfloat64m1_t yv = __riscv_vle64_v_f64m1(y + i, vl);
        yv = __riscv_vfmacc_vf_f64m1(yv, a, xv, vl);
        __riscv_vse64_v_f64m1(y + i, yv, vl);
    }
}
