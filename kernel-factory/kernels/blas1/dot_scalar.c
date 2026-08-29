/* Scalar reference for dot product.
 * Sequential fma accumulation — single rounding per step.
 * NOTE: the RVV implementation uses a tree reduction (vfredusum), so the
 * two orderings differ in low bits. The gate for reductions is a tight
 * relative tolerance (1e-12), NOT bit-exactness. See kernels/README.md. */
#include <math.h>
#include <stddef.h>

#include "blas1.h"

double dot_scalar(size_t n, const double *x, const double *y) {
    double s = 0.0;
    for (size_t i = 0; i < n; ++i) {
        s = fma(x[i], y[i], s);
    }
    return s;
}
