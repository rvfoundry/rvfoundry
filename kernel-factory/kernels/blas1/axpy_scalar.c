/* Scalar reference for y = a*x + y.
 * Uses fma() so each element is a single rounding, bit-identical to the
 * RVV vfmacc implementation (both are hardware FMA on riscv64). */
#include <math.h>
#include <stddef.h>

#include "blas1.h"

void axpy_scalar(size_t n, double a, const double *x, double *y) {
    for (size_t i = 0; i < n; ++i) {
        y[i] = fma(a, x[i], y[i]);
    }
}
