/* fx5dsp: the per-sample loops of mix5's fx (fx5.py), which numpy can't vectorise. Built on first use by fx5.py:
     gcc -O2 -shared -fPIC fx5dsp.c -o fx5dsp.so -lm
   All buffers are contiguous double arrays of length n; coefficients are one-pole factors 1 - exp(-1 / (time * sr)). */
#include <math.h>
#include <stdlib.h>
#include <string.h>

/* asymmetric one-pole follower: rises with att, falls with rel (att = 1: instant rise) */
void follow(const double *x, double *y, long n, double att, double rel, double y0) {
    double c = y0;
    for (long i = 0; i < n; i++) {
        double v = x[i];
        c += (v > c ? att : rel) * (v - c);
        y[i] = c;
    }
}

/* rises with a one-pole (att), falls on a straight line of step per sample, never below the input */
void ramp(const double *x, double *y, long n, double att, double step, double y0) {
    double c = y0;
    for (long i = 0; i < n; i++) {
        double v = x[i];
        if (v > c) c += att * (v - c);
        else { c -= step; if (c < v) c = v; }
        y[i] = c;
    }
}

/* time-varying TPT state-variable filter (Zavalishin), one channel. g = tan(pi f / sr), k = 1 / Q, per sample.
   mode 0 lowpass, 1 highpass, 2 bandpass (unity peak), 3 notch, 4 allpass. state: 2 doubles, carried in and out. */
void svf(const double *x, double *y, long n, const double *g, const double *k, int mode, double *state) {
    double ic1 = state[0], ic2 = state[1];
    for (long i = 0; i < n; i++) {
        double G = g[i], K = k[i];
        double a1 = 1.0 / (1.0 + G * (G + K)), a2 = G * a1, a3 = G * a2;
        double v0 = x[i], v3 = v0 - ic2;
        double v1 = a1 * ic1 + a2 * v3, v2 = ic2 + a2 * ic1 + a3 * v3;
        ic1 = 2 * v1 - ic1; ic2 = 2 * v2 - ic2;
        double o;
        switch (mode) {
            case 0: o = v2; break;
            case 1: o = v0 - K * v1 - v2; break;
            case 2: o = K * v1; break;
            case 3: o = v0 - K * v1; break;
            default: o = v0 - 2 * K * v1; break;
        }
        y[i] = o;
    }
    state[0] = ic1; state[1] = ic2;
}

/* modulated delay with feedback, one channel: y[i] = x[i - d[i]] read by linear interpolation from a line that also takes
   fb * its own output (flanger, chorus). d in samples, 1 to maxd. */
void moddelay(const double *x, double *y, long n, const double *d, double fb, long maxd) {
    long L = maxd + 4; double *buf = calloc(L, sizeof(double)); long w = 0;
    for (long i = 0; i < n; i++) {
        double di = d[i]; if (di < 1) di = 1; if (di > maxd) di = maxd;
        double rp = (double)w - di; while (rp < 0) rp += L;
        long r0 = (long)rp; double fr = rp - r0; long r1 = (r0 + 1) % L;
        /* reading behind the write head: r0 is older, r0 + 1 newer */
        double out = buf[r0 % L] * (1 - fr) + buf[r1] * fr;
        buf[w] = x[i] + fb * out;
        w = (w + 1) % L;
        y[i] = out;
    }
    free(buf);
}
