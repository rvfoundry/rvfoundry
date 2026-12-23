/* RVV implementation of dot product.
 * VLEN-agnostic: vsetvlmax probes hardware VLEN at runtime.
 * Accumulates with vfmacc (single rounding), reduces with vfredusum
 * (tree reduction — different order than the scalar reference). */
#include <riscv_vector.h>
#include <stddef.h>

#include "blas1.h"

double dot_rvv(size_t n, const double *x, const double *y) {
    size_t vlmax = __riscv_vsetvlmax_e64m1();
    vfloat64m1_t acc = __riscv_vfmv_v_f_f64m1(0.0, vlmax);
    for (size_t i = 0; i < n; i += vlmax) {
        size_t vl = __riscv_vsetvl_e64m1(n - i);
        vfloat64m1_t xv = __riscv_vle64_v_f64m1(x + i, vl);
        vfloat64m1_t yv = __riscv_vle64_v_f64m1(y + i, vl);
        acc = __riscv_vfmacc_vv_f64m1_tu(acc, xv, yv, vl);
    }
    /* Tail lanes of acc are 0.0 (vfmv init), so reducing all vlmax lanes
     * is exact — the partial-tails contribute zero. */
    vfloat64m1_t red = __riscv_vfredusum_vs_f64m1_f64m1(
        acc, __riscv_vfmv_v_f_f64m1(0.0, vlmax), vlmax);
    return __riscv_vfmv_f_s_f64m1_f64(red);
}
