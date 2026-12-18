/* Front-to-back alpha compositing of projected Gaussians, one image.
   Records for every Gaussian the largest transmittance T in front of it and the largest
   alpha * T, over the pixels where it is visible (alpha >= amin, T >= tmin).
   Rules: src/render.py. Called by src/occlusion.py. */
#include <math.h>

/* order: far-sorted indices, nearest first. cov = [a b; b c] incl. low-pass. rgb, image: may be 0.
   T: H*W, set to 1 by the caller. best_t, best_at: running maxima, updated in place. */
void composite(long n, const long *order, const double *u, const double *v,
               const double *a, const double *b, const double *c, const double *op,
               const double *rgb, long W, long H, double amin, double amax, double tmin, double tstop,
               double *T, double *best_t, double *best_at, double *image)
{
    for (long s = 0; s < n; s++) {
        long k = order[s];
        if (op[k] < amin) continue;
        double det = a[k] * c[k] - b[k] * b[k];
        if (!(det > 0)) continue;
        double qmax = 2 * log(op[k] / amin), ry = sqrt(qmax * c[k]);
        double A = c[k] / det, bt = best_t[k], bat = best_at[k];
        long y0 = (long)fmax(0, floor(v[k] - ry - 0.5)), y1 = (long)fmin(H - 1, ceil(v[k] + ry - 0.5));
        for (long y = y0; y <= y1; y++) {
            double dy = y + 0.5 - v[k], B = b[k] * dy / det, C = a[k] * dy * dy / det;
            double disc = B * B - A * (C - qmax);
            if (disc < -1e-9 * (1 + B * B)) continue;
            double h = sqrt(fmax(disc, 0)) / A, m = u[k] + B / A - 0.5;
            long x0 = (long)fmax(0, floor(m - h)), x1 = (long)fmin(W - 1, ceil(m + h));
            for (long x = x0; x <= x1; x++) {
                long p = y * W + x;
                double t = T[p];
                if (t < tstop) continue;
                double dx = x + 0.5 - u[k];
                double al = op[k] * exp(-0.5 * (A * dx * dx - 2 * B * dx + C));
                if (al < amin) continue;
                if (al > amax) al = amax;
                if (t >= tmin) {
                    if (t > bt) bt = t;
                    if (al * t > bat) bat = al * t;
                }
                if (image) for (int j = 0; j < 3; j++) image[3 * p + j] += al * t * rgb[3 * k + j];
                T[p] = t * (1 - al);
            }
        }
        best_t[k] = bt; best_at[k] = bat;
    }
}
