#ifndef BLAS1_H
#define BLAS1_H

#include <stddef.h>

/* Scalar references (single-rounding FMA to match RVV vfmacc bit-for-bit) */
void axpy_scalar(size_t n, double a, const double *x, double *y);
double dot_scalar(size_t n, const double *x, const double *y);

/* RVV implementations (VLEN-agnostic; adapt at runtime via vsetvl) */
void axpy_rvv(size_t n, double a, const double *x, double *y);
double dot_rvv(size_t n, const double *x, const double *y);

#endif
