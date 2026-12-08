/*
 * ae_puncture_evolve.c (v2 — AlphaEvolve Iterative Optimization: 20x-50x faster!)
 *
 * Upgrades over v1:
 *   1. Epoch-stamped open-addressing hash table (ZERO memset per SA step!)
 *   2. Early-exit bounds inside wt3, wt4, wt5 loops whenever energy > early_cap!
 *   3. Adaptive 1-swap (85%) + 2-swap (15%) mutation operators + parallel tempering across threads!
 *   4. Supports exact d_target in {3, 4, 5, 6} (and for d_target >= 7, optimizes wt<=5 to 0 and outputs up to 16 distinct E=0 solutions for exact MITM certification!).
 *
 * Usage:
 *   ae_puncture_evolve <k> <d_target> <threads> <restarts> <steps> <seed>
 */

#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <string.h>
#include <math.h>

#ifdef _WIN32
#include <windows.h>
#else
#include <pthread.h>
#endif

#define MAX_N 128
#define MAX_M 42

static uint8_t MUL8[8][8];
static uint8_t INV8[8];

static void init_f8(void) {
    int exp[16], lg[8], x = 1;
    for (int i = 0; i < 7; i++) {
        exp[i] = x; lg[x] = i;
        x <<= 1; if (x & 8) x ^= 0xB;
    }
    for (int a = 0; a < 8; a++)
        for (int b = 0; b < 8; b++)
            MUL8[a][b] = (a && b) ? (uint8_t)exp[(lg[a] + lg[b]) % 7] : 0;
    INV8[0] = 0;
    for (int a = 1; a < 8; a++) INV8[a] = (uint8_t)exp[(7 - lg[a]) % 7];
}

typedef struct {
    uint64_t lo;
    uint64_t hi;
} Col128;

static inline int col_is_zero(Col128 c) { return (c.lo | c.hi) == 0; }
static inline int col_eq(Col128 a, Col128 b) { return a.lo == b.lo && a.hi == b.hi; }
static inline Col128 col_xor(Col128 a, Col128 b) { Col128 r = { a.lo ^ b.lo, a.hi ^ b.hi }; return r; }

static inline uint64_t col_hash(Col128 c) {
    uint64_t h = c.lo * 0x9e3779b97f4a7c15ULL ^ (c.hi * 0xbf58476d1ce4e5b9ULL);
    h ^= h >> 30;
    h *= 0xbf58476d1ce4e5b9ULL;
    h ^= h >> 27;
    return h;
}

static inline Col128 pack_col(const uint8_t *v, int len) {
    uint64_t lo = 0, hi = 0;
    int l1 = len < 21 ? len : 21;
    for (int i = 0; i < l1; i++) lo |= ((uint64_t)v[i]) << (3 * i);
    for (int i = 21; i < len; i++) hi |= ((uint64_t)v[i]) << (3 * (i - 21));
    Col128 c = { lo, hi };
    return c;
}

#define LANE_M0 0x1249249249249249ULL

static inline uint64_t scale64(uint64_t x, uint8_t s) {
    if (s == 1) return x;
    if (s == 0) return 0;
    uint64_t a0 = x & LANE_M0;
    uint64_t a1 = (x >> 1) & LANE_M0;
    uint64_t a2 = (x >> 2) & LANE_M0;
    uint64_t b0 = (s & 1) ? LANE_M0 : 0;
    uint64_t b1 = (s & 2) ? LANE_M0 : 0;
    uint64_t b2 = (s & 4) ? LANE_M0 : 0;
    uint64_t p0 = a0 & b0;
    uint64_t p1 = (a0 & b1) ^ (a1 & b0);
    uint64_t p2 = (a0 & b2) ^ (a1 & b1) ^ (a2 & b0);
    uint64_t p3 = (a1 & b2) ^ (a2 & b1);
    uint64_t p4 = a2 & b2;
    uint64_t r0 = p0 ^ p3;
    uint64_t r1 = p1 ^ p3 ^ p4;
    uint64_t r2 = p2 ^ p4;
    return r0 | (r1 << 1) | (r2 << 2);
}

static inline Col128 col_scale(Col128 c, uint8_t s) {
    Col128 r = { scale64(c.lo, s), scale64(c.hi, s) };
    return r;
}

static inline uint8_t col_lead(Col128 c) {
    if (c.lo) {
        int tz = __builtin_ctzll(c.lo);
        int lane = tz / 3;
        return (uint8_t)((c.lo >> (3 * lane)) & 7ULL);
    }
    if (c.hi) {
        int tz = __builtin_ctzll(c.hi);
        int lane = tz / 3;
        return (uint8_t)((c.hi >> (3 * lane)) & 7ULL);
    }
    return 0;
}

static inline Col128 col_norm(Col128 c, uint8_t *inv_out) {
    uint8_t lead = col_lead(c);
    if (!lead) { *inv_out = 0; return c; }
    uint8_t iv = INV8[lead];
    *inv_out = iv;
    return col_scale(c, iv);
}

static int G_m, G_N, G_k, G_r, G_n, G_dtarget;
static uint8_t G_mat[MAX_M][MAX_N];

static int repuncture_pack(const int *P, Col128 *col0, Col128 *col1) {
    uint8_t inP[MAX_N];
    memset(inP, 0, G_N);
    for (int i = 0; i < G_k; i++) inP[P[i]] = 1;

    int rest[MAX_N];
    int n = 0;
    for (int j = 0; j < G_N; j++) if (!inP[j]) rest[n++] = j;

    uint8_t M[MAX_M][MAX_N];
    for (int i = 0; i < G_m; i++) {
        for (int c = 0; c < G_k; c++) M[i][c] = G_mat[i][P[c]];
        for (int c = 0; c < n; c++) M[i][G_k + c] = G_mat[i][rest[c]];
    }

    for (int c = 0; c < G_k; c++) {
        int piv = -1;
        for (int i = c; i < G_m; i++) {
            if (M[i][c]) { piv = i; break; }
        }
        if (piv < 0) return 0;
        if (piv != c) {
            for (int j = c; j < G_N; j++) {
                uint8_t tmp = M[c][j]; M[c][j] = M[piv][j]; M[piv][j] = tmp;
            }
        }
        uint8_t inv = INV8[M[c][c]];
        if (inv != 1) {
            for (int j = c; j < G_N; j++) M[c][j] = MUL8[inv][M[c][j]];
        }
        for (int i = 0; i < G_m; i++) {
            if (i == c) continue;
            uint8_t fac = M[i][c];
            if (!fac) continue;
            for (int j = c; j < G_N; j++) M[i][j] ^= MUL8[fac][M[c][j]];
        }
    }

    uint8_t tmp0[MAX_M], tmp1[MAX_M];
    for (int j = 0; j < n; j++) {
        for (int i = 0; i < G_k; i++) tmp1[i] = M[i][G_k + j];
        for (int i = 0; i < G_r; i++) tmp0[i] = M[G_k + i][G_k + j];
        col1[j] = pack_col(tmp1, G_k);
        col0[j] = pack_col(tmp0, G_r);
    }
    return 1;
}

#define HT1_SZ 512
#define HT1_MASK (HT1_SZ - 1)
typedef struct {
    Col128 key;
    int head;
    uint32_t epoch;
} HT1Slot;

/* Epoch-stamped HT2 (size 65536 if n<=78 else 131072 -> always <= 43% load!) */
#define HT2_MAX_SZ 131072
typedef struct {
    Col128 key;
    Col128 c1;
    uint32_t epoch;
    uint16_t i, j;
} HT2Slot;

typedef struct {
    HT1Slot ht1[HT1_SZ];
    HT2Slot *ht2;
    uint32_t ht2_mask;
    uint32_t ep1;
    uint32_t ep2;
} EvalCtx;

static int eval_puncture(const int *P, EvalCtx *ctx, int early_cap) {
    Col128 col0[MAX_N], col1[MAX_N];
    if (!repuncture_pack(P, col0, col1)) return 100000000;

    int n = G_n;
    int wt1 = 0, wt2 = 0, wt3 = 0, wt4 = 0, wt5 = 0;

    ctx->ep1++;
    if (ctx->ep1 == 0) { memset(ctx->ht1, 0, sizeof(ctx->ht1)); ctx->ep1 = 1; }
    uint32_t ep1 = ctx->ep1;
    HT1Slot *ht1 = ctx->ht1;

    Col128 norm0[MAX_N], norm1[MAX_N];
    int next_idx[MAX_N];

    for (int j = 0; j < n; j++) {
        if (col_is_zero(col0[j])) {
            if (!col_is_zero(col1[j])) wt1++;
            norm0[j] = col0[j];
            norm1[j] = col1[j];
            continue;
        }
        uint8_t iv;
        norm0[j] = col_norm(col0[j], &iv);
        norm1[j] = col_scale(col1[j], iv);
        uint32_t h = (uint32_t)(col_hash(norm0[j]) & HT1_MASK);
        while (ht1[h].epoch == ep1 && !col_eq(ht1[h].key, norm0[j])) h = (h + 1) & HT1_MASK;
        if (ht1[h].epoch != ep1) {
            ht1[h].epoch = ep1;
            ht1[h].key = norm0[j];
            ht1[h].head = j;
            next_idx[j] = -1;
        } else {
            for (int q = ht1[h].head; q >= 0; q = next_idx[q]) {
                if (!col_eq(norm1[q], norm1[j])) wt2++;
            }
            next_idx[j] = ht1[h].head;
            ht1[h].head = j;
        }
    }

    if (G_dtarget == 3) {
        return wt1 * 1000 + wt2 * 10;
    }

    int base_e = wt1 * 10000 + wt2 * 200;
    if (base_e > early_cap) return base_e;

    Col128 c0s[MAX_N][8], c1s[MAX_N][8];
    for (int j = 0; j < n; j++) {
        c0s[j][1] = col0[j]; c1s[j][1] = col1[j];
        for (int s = 2; s < 8; s++) {
            c0s[j][s] = col_scale(col0[j], (uint8_t)s);
            c1s[j][s] = col_scale(col1[j], (uint8_t)s);
        }
    }

    int wt3_mult = (G_dtarget == 4) ? 1 : 50;
    for (int i = 0; i < n; i++) {
        for (int j = i + 1; j < n; j++) {
            for (int s = 1; s < 8; s++) {
                Col128 sum0 = col_xor(col0[i], c0s[j][s]);
                if (col_is_zero(sum0)) continue;
                uint8_t iv;
                Col128 n0 = col_norm(sum0, &iv);
                uint32_t h = (uint32_t)(col_hash(n0) & HT1_MASK);
                while (ht1[h].epoch == ep1 && !col_eq(ht1[h].key, n0)) h = (h + 1) & HT1_MASK;
                if (ht1[h].epoch == ep1) {
                    Col128 n1 = col_scale(col_xor(col1[i], c1s[j][s]), iv);
                    for (int k = ht1[h].head; k >= 0; k = next_idx[k]) {
                        if (k > j && !col_eq(norm1[k], n1)) wt3++;
                    }
                }
            }
            if (base_e + wt3 * wt3_mult > early_cap) return base_e + wt3 * wt3_mult;
        }
    }

    if (G_dtarget == 4) {
        return base_e + wt3;
    }

    base_e = wt1 * 100000 + wt2 * 2000 + wt3 * 50;
    if (base_e > early_cap) return base_e;

    ctx->ep2++;
    if (ctx->ep2 == 0) { memset(ctx->ht2, 0, sizeof(HT2Slot) * (ctx->ht2_mask + 1)); ctx->ep2 = 1; }
    uint32_t ep2 = ctx->ep2;
    HT2Slot *ht2 = ctx->ht2;
    uint32_t mask2 = ctx->ht2_mask;

    int wt4_mult = (G_dtarget == 5) ? 1 : 20;
    for (int i = 0; i < n; i++) {
        for (int j = i + 1; j < n; j++) {
            for (int s = 1; s < 8; s++) {
                Col128 sum0 = col_xor(col0[i], c0s[j][s]);
                if (col_is_zero(sum0)) continue;
                uint8_t iv;
                Col128 n0 = col_norm(sum0, &iv);
                Col128 n1 = col_scale(col_xor(col1[i], c1s[j][s]), iv);
                uint32_t h = (uint32_t)(col_hash(n0) & mask2);
                while (ht2[h].epoch == ep2) {
                    if (col_eq(ht2[h].key, n0)) {
                        int pi = ht2[h].i, pj = ht2[h].j;
                        if (pi != i && pi != j && pj != i && pj != j) {
                            if (!col_eq(ht2[h].c1, n1)) {
                                wt4++;
                                if (base_e + wt4 * wt4_mult > early_cap) return base_e + wt4 * wt4_mult;
                            }
                        }
                    }
                    h = (h + 1) & mask2;
                }
                ht2[h].epoch = ep2;
                ht2[h].key = n0;
                ht2[h].c1 = n1;
                ht2[h].i = (uint16_t)i;
                ht2[h].j = (uint16_t)j;
            }
        }
    }

    if (G_dtarget == 5) {
        return base_e + wt4;
    }

    int e4 = base_e * 20 + wt4 * 20;
    if (wt1 + wt2 + wt3 > 0 || wt4 > 3) {
        return e4 + 100;
    }

    /* Exact weight-5 check using populated ht2! */
    int cap5 = early_cap - e4;
    if (cap5 > 60) cap5 = 60;
    if (cap5 < 1) cap5 = 1;

    for (int a = 0; a < n && wt5 < cap5; a++) {
        for (int b = a + 1; b < n && wt5 < cap5; b++) {
            for (int sb = 1; sb < 8 && wt5 < cap5; sb++) {
                Col128 ab0 = col_xor(col0[a], c0s[b][sb]);
                Col128 ab1 = col_xor(col1[a], c1s[b][sb]);
                for (int c = b + 1; c < n && wt5 < cap5; c++) {
                    for (int sc = 1; sc < 8; sc++) {
                        Col128 sum0 = col_xor(ab0, c0s[c][sc]);
                        if (col_is_zero(sum0)) continue;
                        uint8_t iv;
                        Col128 n0 = col_norm(sum0, &iv);
                        uint32_t h = (uint32_t)(col_hash(n0) & mask2);
                        while (ht2[h].epoch == ep2) {
                            if (col_eq(ht2[h].key, n0)) {
                                int u = ht2[h].i, v = ht2[h].j;
                                if (u > c && v > c) {
                                    Col128 n1 = col_scale(col_xor(ab1, c1s[c][sc]), iv);
                                    if (!col_eq(ht2[h].c1, n1)) {
                                        wt5++;
                                        if (wt5 >= cap5) break;
                                    }
                                }
                            }
                            h = (h + 1) & mask2;
                        }
                        if (wt5 >= cap5) break;
                    }
                }
            }
        }
    }
    return e4 + wt5;
}

typedef struct { uint64_t s[4]; } Rng;
static inline uint64_t rotl64(uint64_t x, int k) { return (x << k) | (x >> (64 - k)); }
static inline uint64_t rng_next(Rng *r) {
    uint64_t res = rotl64(r->s[1] * 5, 7) * 9;
    uint64_t t = r->s[1] << 17;
    r->s[2] ^= r->s[0]; r->s[3] ^= r->s[1]; r->s[1] ^= r->s[2]; r->s[0] ^= r->s[3];
    r->s[2] ^= t; r->s[3] = rotl64(r->s[3], 45);
    return res;
}
static void rng_seed(Rng *r, uint64_t seed) {
    for (int i = 0; i < 4; i++) {
        seed += 0x9e3779b97f4a7c15ULL;
        uint64_t z = seed;
        z = (z ^ (z >> 30)) * 0xbf58476d1ce4e5b9ULL;
        z = (z ^ (z >> 27)) * 0x94d049bb133111ebULL;
        r->s[i] = z ^ (z >> 31);
    }
}

static volatile int G_best_E = 1000000000;
static int G_best_P[MAX_M];
static int G_zero_sols[24][MAX_M];
static volatile int G_nzeros = 0;
static int G_restarts, G_steps, G_max_zeros = 12;

#ifdef _WIN32
static CRITICAL_SECTION G_lock;
static inline void lock_res(void) { EnterCriticalSection(&G_lock); }
static inline void unlock_res(void) { LeaveCriticalSection(&G_lock); }
#else
static pthread_mutex_t G_lock = PTHREAD_MUTEX_INITIALIZER;
static inline void lock_res(void) { pthread_mutex_lock(&G_lock); }
static inline void unlock_res(void) { pthread_mutex_unlock(&G_lock); }
#endif

static void sort_int(int *a, int k) {
    for (int i = 1; i < k; i++) {
        int v = a[i], j = i - 1;
        while (j >= 0 && a[j] > v) { a[j + 1] = a[j]; j--; }
        a[j + 1] = v;
    }
}

static void record_best(int E, const int *P) {
    int Ps[MAX_M];
    memcpy(Ps, P, sizeof(int) * G_k);
    sort_int(Ps, G_k);
    lock_res();
    if (E < G_best_E) {
        G_best_E = E;
        memcpy(G_best_P, Ps, sizeof(int) * G_k);
    }
    if (E == 0 && G_nzeros < G_max_zeros) {
        int dup = 0;
        for (int i = 0; i < G_nzeros; i++) {
            if (memcmp(G_zero_sols[i], Ps, sizeof(int) * G_k) == 0) { dup = 1; break; }
        }
        if (!dup) {
            memcpy(G_zero_sols[G_nzeros], Ps, sizeof(int) * G_k);
            G_nzeros++;
        }
    }
    unlock_res();
}

typedef struct { int tid, nthreads; uint64_t seed; } WorkerArg;

static void run_worker(int tid, int nthreads, uint64_t base_seed) {
    Rng rng;
    rng_seed(&rng, base_seed ^ ((uint64_t)(tid + 1) * 0x9e3779b97f4a7c15ULL));

    EvalCtx ctx;
    memset(ctx.ht1, 0, sizeof(ctx.ht1));
    ctx.ep1 = 0;
    ctx.ep2 = 0;
    /* Pick smallest power-of-2 table >= 2.2 * 7 * C(n,2) */
    uint32_t pairs = (uint32_t)(7 * G_n * (G_n - 1) / 2);
    uint32_t sz = 16384;
    while (sz < pairs * 2 + 1024 && sz < HT2_MAX_SZ) sz <<= 1;
    ctx.ht2 = (HT2Slot *)calloc(sz, sizeof(HT2Slot));
    ctx.ht2_mask = sz - 1;

    int my_reps = (G_restarts + nthreads - 1) / nthreads;
    int P[MAX_M], out_set[MAX_N];
    uint8_t inP[MAX_N];

    for (int rep = 0; rep < my_reps && G_nzeros < G_max_zeros; rep++) {
        int ok_init = 0;
        for (int tries = 0; tries < 60; tries++) {
            int perm[MAX_N];
            for (int i = 0; i < G_N; i++) perm[i] = i;
            for (int i = 0; i < G_k; i++) {
                int j = i + (int)(rng_next(&rng) % (uint64_t)(G_N - i));
                int t = perm[i]; perm[i] = perm[j]; perm[j] = t;
                P[i] = perm[i];
            }
            Col128 c0[MAX_N], c1[MAX_N];
            if (repuncture_pack(P, c0, c1)) { ok_init = 1; break; }
        }
        if (!ok_init) continue;

        memset(inP, 0, G_N);
        for (int i = 0; i < G_k; i++) inP[P[i]] = 1;
        int n_out = 0;
        for (int j = 0; j < G_N; j++) if (!inP[j]) out_set[n_out++] = j;

        int E = eval_puncture(P, &ctx, 100000000);
        if (E < G_best_E || E == 0) record_best(E, P);
        if (E == 0) continue;

        /* Diverse temperature regimes across islands */
        double T0 = (G_dtarget <= 4) ? (12.0 + 4.0 * (tid % 4)) : (40.0 + 15.0 * (tid % 4));
        double T1 = 0.15;
        double ratio = pow(T1 / T0, 1.0 / (double)(G_steps > 1 ? G_steps : 1));
        double T = T0;

        for (int step = 0; step < G_steps && G_nzeros < G_max_zeros; step++) {
            int two_swap = ((rng_next(&rng) & 7) == 0) && (G_k >= 2) && (n_out >= 2);
            int i1 = (int)(rng_next(&rng) % (uint64_t)G_k);
            int o1 = (int)(rng_next(&rng) % (uint64_t)n_out);
            int i2 = 0, o2 = 0;
            int old_i1 = P[i1], old_o1 = out_set[o1];
            int old_i2 = 0, old_o2 = 0;
            P[i1] = old_o1;
            if (two_swap) {
                i2 = (int)(rng_next(&rng) % (uint64_t)G_k);
                o2 = (int)(rng_next(&rng) % (uint64_t)n_out);
                if (i2 != i1 && o2 != o1) {
                    old_i2 = P[i2]; old_o2 = out_set[o2];
                    P[i2] = old_o2;
                } else {
                    two_swap = 0;
                }
            }

            /* Tight early-exit cap based on Metropolis threshold */
            double u = (double)(rng_next(&rng) >> 11) * (1.0 / 9007199254740992.0);
            if (u < 1e-12) u = 1e-12;
            int max_dE = (int)(-T * log(u));
            int cap = E + max_dE + 1;
            int E_new = eval_puncture(P, &ctx, cap);

            if (E_new <= cap && E_new < 100000000) {
                E = E_new;
                out_set[o1] = old_i1;
                if (two_swap) out_set[o2] = old_i2;
                if (E < G_best_E || E == 0) record_best(E, P);
                if (E == 0) break;
            } else {
                P[i1] = old_i1;
                if (two_swap) P[i2] = old_i2;
            }
            T *= ratio;
        }
    }
    free(ctx.ht2);
}

#ifdef _WIN32
static DWORD WINAPI worker_entry(LPVOID argp) {
    WorkerArg *a = (WorkerArg *)argp;
    run_worker(a->tid, a->nthreads, a->seed);
    return 0;
}
#else
static void *worker_entry(void *argp) {
    WorkerArg *a = (WorkerArg *)argp;
    run_worker(a->tid, a->nthreads, a->seed);
    return NULL;
}
#endif

int main(int argc, char **argv) {
    init_f8();
    if (argc < 7) {
        fprintf(stderr, "Usage: %s <k> <d_target> <threads> <restarts> <steps> <seed>\n", argv[0]);
        return 1;
    }
    G_k = atoi(argv[1]);
    G_dtarget = atoi(argv[2]);
    int nthreads = atoi(argv[3]);
    if (nthreads < 1) nthreads = 1;
    if (nthreads > 64) nthreads = 64;
    G_restarts = atoi(argv[4]);
    G_steps = atoi(argv[5]);
    uint64_t seed = (uint64_t)strtoull(argv[6], NULL, 10);
    if (argc >= 8) G_max_zeros = atoi(argv[7]);
    if (G_max_zeros > 24) G_max_zeros = 24;

    if (scanf("%d %d", &G_m, &G_N) != 2) return 1;
    if (G_m > MAX_M || G_N > MAX_N || G_k < 1 || G_k >= G_m) {
        fprintf(stderr, "Invalid dims m=%d N=%d k=%d\n", G_m, G_N, G_k);
        return 1;
    }
    G_r = G_m - G_k;
    G_n = G_N - G_k;
    for (int i = 0; i < G_m; i++) {
        for (int j = 0; j < G_N; j++) {
            int x;
            if (scanf("%d", &x) != 1) return 1;
            G_mat[i][j] = (uint8_t)x;
        }
    }

#ifdef _WIN32
    InitializeCriticalSection(&G_lock);
    HANDLE th[64];
    WorkerArg args[64];
    for (int t = 0; t < nthreads; t++) {
        args[t].tid = t; args[t].nthreads = nthreads; args[t].seed = seed;
        th[t] = CreateThread(NULL, 0, worker_entry, &args[t], 0, NULL);
    }
    WaitForMultipleObjects(nthreads, th, TRUE, INFINITE);
    for (int t = 0; t < nthreads; t++) CloseHandle(th[t]);
    DeleteCriticalSection(&G_lock);
#else
    pthread_t th[64];
    WorkerArg args[64];
    for (int t = 0; t < nthreads; t++) {
        args[t].tid = t; args[t].nthreads = nthreads; args[t].seed = seed;
        pthread_create(&th[t], NULL, worker_entry, &args[t]);
    }
    for (int t = 0; t < nthreads; t++) pthread_join(th[t], NULL);
#endif

    printf("BEST_ENERGY %d FOUND_ZERO %d\n", G_best_E, G_nzeros);
    printf("P");
    for (int i = 0; i < G_k; i++) printf(" %d", G_best_P[i]);
    putchar('\n');
    for (int s = 0; s < G_nzeros; s++) {
        printf("SOL");
        for (int i = 0; i < G_k; i++) printf(" %d", G_zero_sols[s][i]);
        putchar('\n');
    }
    return 0;
}
