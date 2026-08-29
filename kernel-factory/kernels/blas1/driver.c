/* A/B driver: runs scalar reference and RVV implementation on identical
 * inputs, prints max_abs_diff, NaN/Inf offender count, and per-impl times.
 *
 * Usage: kernel_bench [n] [reps]
 *   n    vector length (default 1000003 — exercises partial-tail vsetvl)
 *   reps iterations per impl for timing (default 20)
 *
 * Output is line-oriented key=value for the gate runner to parse. */
#include <math.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

#include "blas1.h"

static uint64_t rng_state = 42u;
static double rnd(void) {
    rng_state = rng_state * 6364136223846793005ULL + 1442695040888963407ULL;
    return (double)(rng_state >> 11) * 0x1p-53 * 2e6 - 1e6;
}

static double now_us(void) {
    struct timespec ts;
    clock_gettime(CLOCK_MONOTONIC, &ts);
    return (double)ts.tv_sec * 1e6 + (double)ts.tv_nsec / 1e3;
}

static size_t count_nan_inf(const double *v, size_t n) {
    size_t c = 0;
    for (size_t i = 0; i < n; ++i) {
        if (isnan(v[i]) || isinf(v[i])) c++;
    }
    return c;
}

int main(int argc, char **argv) {
    size_t n = (argc > 1) ? (size_t)strtoull(argv[1], NULL, 10) : 1000003u;
    int reps = (argc > 2) ? atoi(argv[2]) : 20;
    if (n == 0 || reps <= 0) return 2;
    const double a = -2.5;

    double *x = malloc(n * sizeof(double));
    double *y0 = malloc(n * sizeof(double)); /* scalar output */
    double *y1 = malloc(n * sizeof(double)); /* rvv output */
    if (!x || !y0 || !y1) return 3;

    for (size_t i = 0; i < n; ++i) { x[i] = rnd(); y0[i] = y1[i] = rnd(); }
    /* edge cases sprinkled in */
    x[7] = 0.0;       y0[7] = y1[7] = -0.0;
    x[13] = 5e-324;   y0[13] = y1[13] = 1.0;   /* denormal input */
    x[99] = 1e140;    y0[99] = y1[99] = 1e-140; /* large finite: after axpy y~2.5e140,
                                                   dot term ~2.5e280 — no overflow */
    x[101] = -0.0;    y0[101] = y1[101] = 3.0;

    double t0 = now_us();
    for (int r = 0; r < reps; ++r) axpy_scalar(n, a, x, y0);
    double t1 = now_us();
    for (int r = 0; r < reps; ++r) axpy_rvv(n, a, x, y1);
    double t2 = now_us();

    double max_abs = 0.0;
    for (size_t i = 0; i < n; ++i) {
        double d = fabs(y0[i] - y1[i]);
        if (d > max_abs) max_abs = d;
    }

    /* Neutralize the axpy outlier before the dot measurement: after 50 axpy
     * reps, y0[99] ~ -1.25e142 (and x[99]=1e140) makes the single product
     * ~ -1.25e282, which dominates the sum and masks reduction-order
     * differences. Dot must measure realistic data. The axpy gate above
     * already verified bit-exactness including all outliers. */
    double x99 = x[99], y99 = y0[99];
    x[99] = x[98];
    y0[99] = y1[99] = y0[98];

    double ds = dot_scalar(n, x, y0);
    double t3 = now_us();
    for (int r = 0; r < reps; ++r) (void)dot_rvv(n, x, y1);
    double t4 = now_us();
    double dr = dot_rvv(n, x, y1);
    x[99] = x99;
    y0[99] = y1[99] = y99;
    /* robust relative diff: never 0/0, never inf from a zero denominator */
    double denom = fabs(ds) > fabs(dr) ? fabs(ds) : fabs(dr);
    if (denom < 1e-300) denom = 1e-300;
    double dot_rel = fabs(dr - ds) / denom;
    size_t dot_offenders = count_nan_inf(x, n) + count_nan_inf(y1, n)
                         + (isnan(ds) || isinf(ds)) + (isnan(dr) || isinf(dr));

    printf("kernel=axpy impl=scalar time_us=%.1f\n", (t1 - t0) / reps);
    printf("kernel=axpy impl=rvv time_us=%.1f\n", (t2 - t1) / reps);
    printf("kernel=axpy max_abs_diff=%.17g nan_offenders=%zu\n",
           max_abs, count_nan_inf(y1, n));
    printf("kernel=dot impl=scalar time_us=%.1f\n", (t3 - t1) / reps);
    printf("kernel=dot impl=rvv time_us=%.1f\n", (t4 - t3) / reps);
    printf("kernel=dot scalar=%.17g rvv=%.17g rel_diff=%.9e nan_offenders=%zu\n",
           ds, dr, dot_rel, dot_offenders);

    free(x); free(y0); free(y1);
    return 0;
}
