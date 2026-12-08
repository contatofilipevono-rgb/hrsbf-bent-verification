/*
 * Zero-trust independent C verifier for F_8 CCZ->CCZ leading-order error coefficients C_{d,err}.
 * Implements:
 *   1. Independent GF(8) arithmetic over F_2[a]/(a^3 + a + 1) and self-dual normal basis {7, 3, 5}.
 *   2. 100% EXACT weight-d MITM enumerator for d = 3, 4, 5 (zero Monte Carlo).
 *   3. Multi-threaded unbiased triple-hash importance sampler (e.g. 32M samples) for d = 4..8,
 *      directly cross-checkable against exact d = 4, 5.
 *
 * Usage:
 *   indep_cd_exact_and_is <mode: exact|is> <d> <k> <r> <n> <w1> <w2> <w3> <nsamples> <seed> <matrix_file>
 *     where w1, w2, w3 are per-symbol weights for qubit Hamming weights 1, 2, 3
 *     (for 8T->CCZ: w1=4, w2=4, w3=4; for 2CS->CCZ: w1=0.8333333333333334, w2=0.3333333333333333, w3=0.5).
 */
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <string.h>
#include <math.h>
#include <pthread.h>

static uint8_t F8_MUL[8][8];
static uint8_t SD_WT[8]; /* Hamming weight in self-dual normal basis {7, 3, 5} */

static void init_f8(void) {
    /* F_2[a]/(a^3 + a + 1), poly = 0b1011 = 11 */
    for (int a = 0; a < 8; a++) {
        for (int b = 0; b < 8; b++) {
            uint8_t p = 0, aa = (uint8_t)a, bb = (uint8_t)b;
            for (int i = 0; i < 3; i++) {
                if (bb & 1) p ^= aa;
                uint8_t hi = aa & 4;
                aa = (uint8_t)((aa << 1) & 7);
                if (hi) aa ^= 3; /* a^3 = a + 1 = 3 */
                bb >>= 1;
            }
            F8_MUL[a][b] = p;
        }
    }
    /* Self-dual normal basis: a0 = 7, a1 = 3, a2 = 5 */
    uint8_t basis[3] = {7, 3, 5};
    /* Verify tr(a_i * a_j) == delta_ij where tr(x) = x ^ x^2 ^ x^4 */
    for (int i = 0; i < 3; i++) {
        for (int j = 0; j < 3; j++) {
            uint8_t p = F8_MUL[basis[i]][basis[j]];
            uint8_t p2 = F8_MUL[p][p];
            uint8_t p4 = F8_MUL[p2][p2];
            uint8_t tr = p ^ p2 ^ p4;
            if (tr != (i == j ? 1 : 0)) {
                fprintf(stderr, "FATAL: basis not self-dual!\n");
                exit(1);
            }
        }
    }
    memset(SD_WT, 0, sizeof(SD_WT));
    for (int b0 = 0; b0 < 2; b0++) {
        for (int b1 = 0; b1 < 2; b1++) {
            for (int b2 = 0; b2 < 2; b2++) {
                uint8_t el = (uint8_t)((b0 ? basis[0] : 0) ^ (b1 ? basis[1] : 0) ^ (b2 ? basis[2] : 0));
                SD_WT[el] = (uint8_t)(b0 + b1 + b2);
            }
        }
    }
}

static inline int count_nz_f8_digits(uint64_t lv, int k) {
    int cnt = 0;
    for (int i = 0; i < k; i++) {
        if ((lv >> (3 * i)) & 7ULL) cnt++;
    }
    return cnt;
}

typedef struct {
    uint64_t syn;
    uint64_t logv;
    uint32_t cols; /* packed: c1 | (c2<<8) | (c3<<16) */
    double wt;     /* product of symbol weights */
} Entry;

static int cmp_entry(const void *a, const void *b) {
    uint64_t sa = ((const Entry *)a)->syn;
    uint64_t sb = ((const Entry *)b)->syn;
    return (sa > sb) - (sa < sb);
}

/* Open-addressed hash index pointing to contiguous slices [start, end) in sorted Entry array */
typedef struct {
    uint64_t key;
    uint32_t start;
    uint32_t count;
} HashSlot;

static HashSlot *ht_table = NULL;
static uint64_t ht_mask = 0;
static const uint64_t EMPTY_KEY = UINT64_MAX;

static inline uint64_t mix64(uint64_t x) {
    x ^= x >> 30;
    x *= 0xbf58476d1ce4e5b9ULL;
    x ^= x >> 27;
    x *= 0x94d049bb133111ebULL;
    x ^= x >> 31;
    return x;
}

static void build_hash_index(const Entry *arr, size_t n_entries) {
    /* Count unique keys */
    size_t uniq = 0;
    for (size_t i = 0; i < n_entries; ) {
        size_t j = i + 1;
        while (j < n_entries && arr[j].syn == arr[i].syn) j++;
        uniq++;
        i = j;
    }
    size_t cap = 16;
    while (cap < uniq * 2) cap <<= 1;
    ht_mask = (uint64_t)(cap - 1);
    ht_table = (HashSlot *)malloc(cap * sizeof(HashSlot));
    if (!ht_table) { fprintf(stderr, "OOM ht_table\n"); exit(1); }
    for (size_t i = 0; i < cap; i++) ht_table[i].key = EMPTY_KEY;

    for (size_t i = 0; i < n_entries; ) {
        size_t j = i + 1;
        while (j < n_entries && arr[j].syn == arr[i].syn) j++;
        uint64_t k = arr[i].syn;
        uint64_t idx = mix64(k) & ht_mask;
        while (ht_table[idx].key != EMPTY_KEY) idx = (idx + 1) & ht_mask;
        ht_table[idx].key = k;
        ht_table[idx].start = (uint32_t)i;
        ht_table[idx].count = (uint32_t)(j - i);
        i = j;
    }
}

static inline const HashSlot *ht_find(uint64_t key) {
    uint64_t idx = mix64(key) & ht_mask;
    while (1) {
        uint64_t k = ht_table[idx].key;
        if (k == key) return &ht_table[idx];
        if (k == EMPTY_KEY) return NULL;
        idx = (idx + 1) & ht_mask;
    }
}

/* Global code data for threads */
static int G_k, G_r, G_n, G_d;
static uint64_t S_tab[128][8];
static uint64_t L_tab[128][8];
static double W_sym[8];
static double W_cdf[8];
static double W_tot;
static Entry *T_arr = NULL;
static size_t T_len = 0;

/* Exact d=3, 4, 5 */
static void run_exact(void) {
    double sum_acc = 0.0, sum_err = 0.0;
    uint64_t hits_acc = 0, hits_err = 0;

    if (G_d == 3) {
        /* Build single-column array */
        size_t n1 = (size_t)G_n * 7;
        Entry *e1 = (Entry *)malloc(n1 * sizeof(Entry));
        size_t idx = 0;
        for (int c = 0; c < G_n; c++) {
            for (int x = 1; x < 8; x++) {
                e1[idx].syn = S_tab[c][x];
                e1[idx].logv = L_tab[c][x];
                e1[idx].cols = (uint32_t)c;
                e1[idx].wt = W_sym[x];
                idx++;
            }
        }
        qsort(e1, n1, sizeof(Entry), cmp_entry);
        build_hash_index(e1, n1);

        for (int i = 0; i < G_n; i++) {
            for (int j = i + 1; j < G_n; j++) {
                for (int x1 = 1; x1 < 8; x1++) {
                    uint64_t s1 = S_tab[i][x1], l1 = L_tab[i][x1];
                    double w1 = W_sym[x1];
                    for (int x2 = 1; x2 < 8; x2++) {
                        uint64_t s12 = s1 ^ S_tab[j][x2];
                        const HashSlot *sl = ht_find(s12);
                        if (!sl) continue;
                        uint64_t l12 = l1 ^ L_tab[j][x2];
                        double w12 = w1 * W_sym[x2];
                        for (uint32_t t = 0; t < sl->count; t++) {
                            const Entry *m = &e1[sl->start + t];
                            if ((int)m->cols > j) {
                                double wt = w12 * (double)m->wt;
                                int ec = count_nz_f8_digits(l12 ^ m->logv, G_k);
                                sum_acc += wt;
                                hits_acc++;
                                if (ec > 0) {
                                    sum_err += wt * ((double)ec / (double)G_k);
                                    hits_err++;
                                }
                            }
                        }
                    }
                }
            }
        }
        free(e1);
    } else if (G_d == 4) {
        size_t n2 = (size_t)G_n * (G_n - 1) / 2 * 49;
        Entry *e2 = (Entry *)malloc(n2 * sizeof(Entry));
        size_t idx = 0;
        for (int i = 0; i < G_n; i++) {
            for (int j = i + 1; j < G_n; j++) {
                for (int x1 = 1; x1 < 8; x1++) {
                    uint64_t s1 = S_tab[i][x1], l1 = L_tab[i][x1];
                    double w1 = W_sym[x1];
                    for (int x2 = 1; x2 < 8; x2++) {
                        e2[idx].syn = s1 ^ S_tab[j][x2];
                        e2[idx].logv = l1 ^ L_tab[j][x2];
                        e2[idx].cols = (uint32_t)(i | (j << 8));
                        e2[idx].wt = w1 * W_sym[x2];
                        idx++;
                    }
                }
            }
        }
        qsort(e2, n2, sizeof(Entry), cmp_entry);
        for (size_t a = 0; a < n2; ) {
            size_t b = a + 1;
            while (b < n2 && e2[b].syn == e2[a].syn) b++;
            for (size_t u = a; u < b; u++) {
                int j1 = (int)((e2[u].cols >> 8) & 0xFF);
                for (size_t v = u + 1; v < b; v++) {
                    int i2 = (int)(e2[v].cols & 0xFF);
                    int j2 = (int)((e2[v].cols >> 8) & 0xFF);
                    int i1 = (int)(e2[u].cols & 0xFF);
                    /* Require strictly ordered pair split: j1 < i2 OR j2 < i1 */
                    if (j1 < i2 || j2 < i1) {
                        double wt = (double)e2[u].wt * (double)e2[v].wt;
                        int ec = count_nz_f8_digits(e2[u].logv ^ e2[v].logv, G_k);
                        sum_acc += wt;
                        hits_acc++;
                        if (ec > 0) {
                            sum_err += wt * ((double)ec / (double)G_k);
                            hits_err++;
                        }
                    }
                }
            }
            a = b;
        }
        free(e2);
    } else if (G_d == 5) {
        /* Exact d=5 via pairs table + (i < j < k) loop requiring pair cols > k */
        size_t n2 = (size_t)G_n * (G_n - 1) / 2 * 49;
        Entry *e2 = (Entry *)malloc(n2 * sizeof(Entry));
        size_t idx = 0;
        for (int i = 0; i < G_n; i++) {
            for (int j = i + 1; j < G_n; j++) {
                for (int x1 = 1; x1 < 8; x1++) {
                    uint64_t s1 = S_tab[i][x1], l1 = L_tab[i][x1];
                    double w1 = W_sym[x1];
                    for (int x2 = 1; x2 < 8; x2++) {
                        e2[idx].syn = s1 ^ S_tab[j][x2];
                        e2[idx].logv = l1 ^ L_tab[j][x2];
                        e2[idx].cols = (uint32_t)(i | (j << 8));
                        e2[idx].wt = w1 * W_sym[x2];
                        idx++;
                    }
                }
            }
        }
        qsort(e2, n2, sizeof(Entry), cmp_entry);
        build_hash_index(e2, n2);

        for (int c1 = 0; c1 < G_n - 4; c1++) {
            for (int c2 = c1 + 1; c2 < G_n - 3; c2++) {
                for (int c3 = c2 + 1; c3 < G_n - 2; c3++) {
                    for (int x1 = 1; x1 < 8; x1++) {
                        uint64_t s1 = S_tab[c1][x1], l1 = L_tab[c1][x1];
                        double w1 = W_sym[x1];
                        for (int x2 = 1; x2 < 8; x2++) {
                            uint64_t s12 = s1 ^ S_tab[c2][x2], l12 = l1 ^ L_tab[c2][x2];
                            double w12 = w1 * W_sym[x2];
                            for (int x3 = 1; x3 < 8; x3++) {
                                uint64_t s123 = s12 ^ S_tab[c3][x3];
                                const HashSlot *sl = ht_find(s123);
                                if (!sl) continue;
                                uint64_t l123 = l12 ^ L_tab[c3][x3];
                                double w123 = w12 * W_sym[x3];
                                for (uint32_t t = 0; t < sl->count; t++) {
                                    const Entry *m = &e2[sl->start + t];
                                    int c4 = (int)(m->cols & 0xFF);
                                    if (c4 > c3) {
                                        double wt = w123 * (double)m->wt;
                                        int ec = count_nz_f8_digits(l123 ^ m->logv, G_k);
                                        sum_acc += wt;
                                        hits_acc++;
                                        if (ec > 0) {
                                            sum_err += wt * ((double)ec / (double)G_k);
                                            hits_err++;
                                        }
                                    }
                                }
                            }
                        }
                    }
                }
            }
        }
        free(e2);
    } else {
        fprintf(stderr, "Exact mode supports d in {3,4,5}\n");
        exit(1);
    }
    printf("EXACT d=%d hits_acc=%llu hits_err=%llu C_d_acc=%.12e C_d_err=%.12e\n",
           G_d, (unsigned long long)hits_acc, (unsigned long long)hits_err, sum_acc, sum_err);
}

/* xorshift64* PRNG */
static inline uint64_t rng_next(uint64_t *st) {
    uint64_t x = *st;
    x ^= x >> 12;
    x ^= x << 25;
    x ^= x >> 27;
    *st = x;
    return x * 2685821657736338717ULL;
}

static inline double rng_u01(uint64_t *st) {
    return (double)(rng_next(st) >> 11) * (1.0 / 9007199254740992.0);
}

static inline int sample_sym(uint64_t *st) {
    double u = rng_u01(st);
    for (int x = 1; x < 7; x++) {
        if (u < W_cdf[x]) return x;
    }
    return 7;
}

typedef struct {
    int tid;
    uint64_t n_samples;
    uint64_t seed;
    double scale;
    double sum_err;
    double sum_err2;
    double sum_acc;
    uint64_t hits_err;
} WorkerArg;

static void *is_worker(void *argp) {
    WorkerArg *wa = (WorkerArg *)argp;
    uint64_t st = wa->seed;
    int p = G_d - 3;
    int cols[8];
    double s_err = 0.0, s_err2 = 0.0, s_acc = 0.0;
    uint64_t hits = 0;
    double scale = wa->scale;

    for (uint64_t it = 0; it < wa->n_samples; it++) {
        /* Uniformly sample p distinct columns from 0..G_n-1 */
        uint64_t lo_mask = 0, hi_mask = 0;
        for (int i = 0; i < p; i++) {
            int c;
            while (1) {
                c = (int)(rng_next(&st) % (uint64_t)G_n);
                if (c < 64) {
                    uint64_t bit = 1ULL << c;
                    if (!(lo_mask & bit)) { lo_mask |= bit; break; }
                } else {
                    uint64_t bit = 1ULL << (c - 64);
                    if (!(hi_mask & bit)) { hi_mask |= bit; break; }
                }
            }
            cols[i] = c;
        }
        uint64_t syn = 0, logv = 0;
        for (int i = 0; i < p; i++) {
            int x = sample_sym(&st);
            syn ^= S_tab[cols[i]][x];
            logv ^= L_tab[cols[i]][x];
        }
        const HashSlot *sl = ht_find(syn);
        if (sl) {
            double local_acc = 0.0, local_err = 0.0;
            for (uint32_t t = 0; t < sl->count; t++) {
                const Entry *m = &T_arr[sl->start + t];
                int c1 = (int)(m->cols & 0xFF);
                int c2 = (int)((m->cols >> 8) & 0xFF);
                int c3 = (int)((m->cols >> 16) & 0xFF);
                int clash = 0;
                if (c1 < 64) { if (lo_mask & (1ULL << c1)) clash = 1; } else { if (hi_mask & (1ULL << (c1 - 64))) clash = 1; }
                if (!clash) {
                    if (c2 < 64) { if (lo_mask & (1ULL << c2)) clash = 1; } else { if (hi_mask & (1ULL << (c2 - 64))) clash = 1; }
                }
                if (!clash) {
                    if (c3 < 64) { if (lo_mask & (1ULL << c3)) clash = 1; } else { if (hi_mask & (1ULL << (c3 - 64))) clash = 1; }
                }
                if (clash) continue;
                double wt = (double)m->wt;
                local_acc += wt;
                int ec = count_nz_f8_digits(logv ^ m->logv, G_k);
                if (ec > 0) {
                    local_err += wt * ((double)ec / (double)G_k);
                }
            }
            if (local_acc > 0.0) {
                s_acc += scale * local_acc;
            }
            if (local_err > 0.0) {
                double val = scale * local_err;
                s_err += val;
                s_err2 += val * val;
                hits++;
            }
        }
    }
    wa->sum_err = s_err;
    wa->sum_err2 = s_err2;
    wa->sum_acc = s_acc;
    wa->hits_err = hits;
    return NULL;
}

static double comb_d(int n, int k) {
    if (k < 0 || k > n) return 0.0;
    double r = 1.0;
    for (int i = 1; i <= k; i++) r = r * (double)(n - k + i) / (double)i;
    return r;
}

static void run_is(uint64_t n_samples, uint64_t seed) {
    /* Build full triple table */
    T_len = (size_t)G_n * (G_n - 1) * (G_n - 2) / 6 * 343;
    T_arr = (Entry *)malloc(T_len * sizeof(Entry));
    if (!T_arr) { fprintf(stderr, "OOM T_arr (%zu)\n", T_len); exit(1); }
    size_t idx = 0;
    for (int c1 = 0; c1 < G_n; c1++) {
        for (int c2 = c1 + 1; c2 < G_n; c2++) {
            for (int c3 = c2 + 1; c3 < G_n; c3++) {
                uint32_t colpack = (uint32_t)(c1 | (c2 << 8) | (c3 << 16));
                for (int x1 = 1; x1 < 8; x1++) {
                    uint64_t s1 = S_tab[c1][x1], l1 = L_tab[c1][x1];
                    double w1 = W_sym[x1];
                    for (int x2 = 1; x2 < 8; x2++) {
                        uint64_t s12 = s1 ^ S_tab[c2][x2], l12 = l1 ^ L_tab[c2][x2];
                        double w12 = w1 * W_sym[x2];
                        for (int x3 = 1; x3 < 8; x3++) {
                            T_arr[idx].syn = s12 ^ S_tab[c3][x3];
                            T_arr[idx].logv = l12 ^ L_tab[c3][x3];
                            T_arr[idx].cols = colpack;
                            T_arr[idx].wt = w12 * W_sym[x3];
                            idx++;
                        }
                    }
                }
            }
        }
    }
    qsort(T_arr, T_len, sizeof(Entry), cmp_entry);
    build_hash_index(T_arr, T_len);

    int n_threads = 8;
    pthread_t th[8];
    WorkerArg wa[8];
    int p = G_d - 3;
    double scale = comb_d(G_n, p) * pow(W_tot, (double)p) / comb_d(G_d, 3);
    uint64_t per_t = n_samples / (uint64_t)n_threads;

    for (int t = 0; t < n_threads; t++) {
        wa[t].tid = t;
        wa[t].n_samples = (t == n_threads - 1) ? (n_samples - per_t * (uint64_t)(n_threads - 1)) : per_t;
        wa[t].seed = mix64(seed + 0x9e3779b97f4a7c15ULL * (uint64_t)(t + 1));
        if (wa[t].seed == 0) wa[t].seed = 123456789ULL + (uint64_t)t;
        wa[t].scale = scale;
        int rc = pthread_create(&th[t], NULL, is_worker, &wa[t]);
        if (rc != 0) {
            fprintf(stderr, "FATAL: pthread_create failed for thread %d (rc=%d)\n", t, rc);
            exit(3);
        }
    }
    double tot_err = 0.0, tot_err2 = 0.0, tot_acc = 0.0;
    uint64_t tot_hits = 0;
    for (int t = 0; t < n_threads; t++) {
        int rc = pthread_join(th[t], NULL);
        if (rc != 0) {
            fprintf(stderr, "FATAL: pthread_join failed for thread %d (rc=%d)\n", t, rc);
            exit(3);
        }
        tot_err += wa[t].sum_err;
        tot_err2 += wa[t].sum_err2;
        tot_acc += wa[t].sum_acc;
        tot_hits += wa[t].hits_err;
    }
    double N = (double)n_samples;
    double mean_err = tot_err / N;
    double var_err = (tot_err2 - N * mean_err * mean_err) / (N - 1.0);
    if (var_err < 0.0) var_err = 0.0;
    double se_err = sqrt(var_err / N);
    double rel_se = (mean_err > 0.0) ? (100.0 * se_err / mean_err) : 0.0;
    double mean_acc = tot_acc / N;
    printf("IS d=%d nsamples=%llu hits_err=%llu C_d_acc=%.12e C_d_err=%.12e se=%.12e rel_se_pct=%.4f ci99_lo=%.12e ci99_hi=%.12e\n",
           G_d, (unsigned long long)n_samples, (unsigned long long)tot_hits,
           mean_acc, mean_err, se_err, rel_se,
           mean_err - 2.576 * se_err, mean_err + 2.576 * se_err);
    free(T_arr);
}

int main(int argc, char **argv) {
    if (argc < 12) {
        fprintf(stderr, "Usage: %s <exact|is> <d> <k> <r> <n> <w1> <w2> <w3> <nsamples> <seed> <mat_file>\n", argv[0]);
        return 1;
    }
    init_f8();
    const char *mode = argv[1];
    G_d = atoi(argv[2]);
    G_k = atoi(argv[3]);
    G_r = atoi(argv[4]);
    G_n = atoi(argv[5]);
    double w1 = atof(argv[6]);
    double w2 = atof(argv[7]);
    double w3 = atof(argv[8]);
    uint64_t nsamples = strtoull(argv[9], NULL, 10);
    uint64_t seed = strtoull(argv[10], NULL, 10);
    const char *mfile = argv[11];

    if (G_r > 21 || G_k > 21 || G_n > 128) {
        fprintf(stderr, "Dimensions out of 64-bit packed bounds: k=%d r=%d n=%d\n", G_k, G_r, G_n);
        return 1;
    }
    W_sym[0] = 0.0;
    W_tot = 0.0;
    for (int x = 1; x < 8; x++) {
        W_sym[x] = (SD_WT[x] == 1) ? w1 : ((SD_WT[x] == 2) ? w2 : w3);
        W_tot += W_sym[x];
    }
    double acc = 0.0;
    for (int x = 1; x < 8; x++) {
        acc += W_sym[x] / W_tot;
        W_cdf[x] = acc;
    }

    FILE *fp = fopen(mfile, "r");
    if (!fp) { fprintf(stderr, "Cannot open %s\n", mfile); return 1; }
    int G1[24][128], G0[24][128];
    for (int i = 0; i < G_k; i++) {
        for (int j = 0; j < G_n; j++) {
            if (fscanf(fp, "%d", &G1[i][j]) != 1) { fprintf(stderr, "Read G1 fail\n"); return 1; }
        }
    }
    for (int i = 0; i < G_r; i++) {
        for (int j = 0; j < G_n; j++) {
            if (fscanf(fp, "%d", &G0[i][j]) != 1) { fprintf(stderr, "Read G0 fail\n"); return 1; }
        }
    }
    fclose(fp);

    for (int c = 0; c < G_n; c++) {
        for (int x = 1; x < 8; x++) {
            uint64_t sv = 0, lv = 0;
            for (int i = 0; i < G_r; i++) {
                sv |= ((uint64_t)F8_MUL[G0[i][c]][x]) << (3 * i);
            }
            for (int i = 0; i < G_k; i++) {
                lv |= ((uint64_t)F8_MUL[G1[i][c]][x]) << (3 * i);
            }
            S_tab[c][x] = sv;
            L_tab[c][x] = lv;
        }
    }

    if (strcmp(mode, "exact") == 0) {
        run_exact();
    } else if (strcmp(mode, "is") == 0) {
        run_is(nsamples, seed);
    } else {
        fprintf(stderr, "Unknown mode %s\n", mode);
        return 1;
    }
    if (ht_table) free(ht_table);
    return 0;
}
