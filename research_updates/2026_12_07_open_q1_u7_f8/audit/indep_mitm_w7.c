/*
 * indep_mitm_w7.c
 * Zero-trust independent exact F_8 qudit Z-distance prover up to weight 7 (d_Z <= 8).
 * Proves exhaustively whether any z in G_0^perp \ G^perp has F_8 Hamming weight <= max_w.
 *
 * Input file format:
 *   n k r max_w
 *   r lines of n integers (0..7) for G0
 *   k lines of n integers (0..7) for G1
 *
 * Output:
 *   PASS NONE_UP_TO <max_w>
 *   or
 *   FOUND weight=<w> ...
 */
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <string.h>
#include <pthread.h>

static uint8_t MUL8[8][8];
static uint8_t INV8[8];

static void init_f8(void) {
    for (int a = 0; a < 8; a++) {
        for (int b = 0; b < 8; b++) {
            int p = 0, x = a, y = b;
            while (y) {
                if (y & 1) p ^= x;
                x <<= 1;
                if (x & 8) x ^= 0xB; /* x^3 + x + 1 */
                y >>= 1;
            }
            MUL8[a][b] = (uint8_t)p;
            if (a > 0 && b > 0 && p == 1) INV8[a] = (uint8_t)b;
        }
    }
    INV8[0] = 0;
}

static inline uint64_t scale_syn(uint64_t s, uint8_t fac, int rows) {
    if (fac == 1) return s;
    uint64_t out = 0;
    for (int i = 0; i < rows; i++) {
        uint8_t d = (uint8_t)((s >> (3 * i)) & 7ULL);
        if (d) out |= ((uint64_t)MUL8[fac][d]) << (3 * i);
    }
    return out;
}

static inline uint64_t canon_syn(uint64_t s, int rows, uint8_t *sc_out) {
    /* Find lowest nonzero 3-bit digit */
    int tz = __builtin_ctzll(s);
    int lane = tz / 3;
    uint8_t fv = (uint8_t)((s >> (3 * lane)) & 7ULL);
    *sc_out = fv;
    if (fv == 1) return s;
    return scale_syn(s, INV8[fv], rows);
}

static inline uint64_t hash64(uint64_t x) {
    x ^= x >> 30;
    x *= 0xbf58476d1ce4e5b9ULL;
    x ^= x >> 27;
    x *= 0x94d049bb133111ebULL;
    x ^= x >> 31;
    return x;
}

/* Open-addressing hash table storing ALL canonical weight <= 3 nonzero syndromes */
typedef struct {
    uint64_t key;    /* canonical G0 syndrome (non-zero; 0 = empty slot) */
    uint64_t syn1_c; /* G1 syndrome scaled by INV8[sc_u] so syn0(u_scaled) == key */
    uint8_t  w;      /* weight of u (1..3) */
    uint8_t  max_i;  /* maximum coordinate index of u */
} Entry;

#define HT_BITS 23
#define HT_SIZE (1ULL << HT_BITS)
#define HT_MASK (HT_SIZE - 1ULL)

static Entry *HT = NULL;
static uint64_t g_ht_used = 0;
static int g_n, g_k, g_r, g_max_w;
static uint64_t S0[8][128];
static uint64_t S1[8][128];
static volatile int g_found = 0;
static int g_found_w = 0;

static void ht_insert_and_check(uint64_t s0, uint64_t s1, uint8_t w, uint8_t max_i) {
    if (g_found) return;
    if (s0 == 0) {
        if (s1 != 0) {
            g_found = 1;
            g_found_w = w;
        }
        return;
    }
    uint8_t sc = 0;
    uint64_t key = canon_syn(s0, g_r, &sc);
    uint64_t s1c = scale_syn(s1, INV8[sc], g_k);

    if (g_ht_used >= (HT_SIZE * 3ULL) / 4ULL) {
        fprintf(stderr, "FATAL: hash table load exceeded 75%% (%llu / %llu)\n",
                (unsigned long long)g_ht_used, (unsigned long long)HT_SIZE);
        exit(3);
    }
    uint64_t slot = hash64(key) & HT_MASK;
    while (HT[slot].key != 0) {
        if (HT[slot].key == key) {
            /* Found collision: scaled u1 ^ u2 has G0 == 0! Check G1 != 0 and weight <= max_w */
            if ((int)HT[slot].w + (int)w <= g_max_w && (HT[slot].syn1_c ^ s1c) != 0) {
                g_found = 1;
                g_found_w = (int)HT[slot].w + (int)w;
                return;
            }
        }
        slot = (slot + 1) & HT_MASK;
    }
    HT[slot].key = key;
    HT[slot].syn1_c = s1c;
    HT[slot].w = w;
    HT[slot].max_i = max_i;
    g_ht_used++;
}

typedef struct {
    int tid;
    int n_threads;
    uint64_t checked_w4;
    int ok;
} ThreadArg;

static uint64_t comb4(int m) {
    if (m < 4) return 0;
    uint64_t mm = (uint64_t)m;
    return (mm * (mm - 1) * (mm - 2) * (mm - 3)) / 24ULL;
}

static void *worker_w4(void *arg) {
    ThreadArg *ta = (ThreadArg *)arg;
    int tid = ta->tid;
    int nt = ta->n_threads;
    int n = g_n, r = g_r, k = g_k;
    uint64_t local_checked = 0;

    /* Enumerate canonical weight-4 vectors v with 3 <= i0 < i1 < i2 < i3 < n, v[i0] = 1 */
    int pair_idx = 0;
    for (int i0 = 3; i0 < n - 3; i0++) {
        uint64_t s0_0 = S0[1][i0];
        uint64_t s1_0 = S1[1][i0];
        for (int i1 = i0 + 1; i1 < n - 2; i1++) {
            if ((pair_idx++ % nt) != tid) continue;
            if (g_found) { ta->checked_w4 = local_checked; ta->ok = 1; return NULL; }
            for (int v1 = 1; v1 <= 7; v1++) {
                uint64_t s0_1 = s0_0 ^ S0[v1][i1];
                uint64_t s1_1 = s1_0 ^ S1[v1][i1];
                for (int i2 = i1 + 1; i2 < n - 1; i2++) {
                    for (int v2 = 1; v2 <= 7; v2++) {
                        uint64_t s0_2 = s0_1 ^ S0[v2][i2];
                        uint64_t s1_2 = s1_1 ^ S1[v2][i2];
                        for (int i3 = i2 + 1; i3 < n; i3++) {
                            for (int v3 = 1; v3 <= 7; v3++) {
                                local_checked++;
                                uint64_t s0 = s0_2 ^ S0[v3][i3];
                                if (s0 == 0) continue; /* weight-4 logical already checked in Step 1 */
                                uint8_t sc = 0;
                                uint64_t key = canon_syn(s0, r, &sc);
                                uint64_t slot = hash64(key) & HT_MASK;
                                while (HT[slot].key != 0) {
                                    if (HT[slot].key == key && HT[slot].max_i < i0) {
                                        uint64_t s1 = s1_2 ^ S1[v3][i3];
                                        uint64_t s1c = scale_syn(s1, INV8[sc], k);
                                        if ((HT[slot].syn1_c ^ s1c) != 0) {
                                            g_found = 1;
                                            g_found_w = (int)HT[slot].w + 4;
                                            ta->checked_w4 = local_checked;
                                            ta->ok = 1;
                                            return NULL;
                                        }
                                    }
                                    slot = (slot + 1) & HT_MASK;
                                }
                            }
                        }
                    }
                }
            }
        }
    }
    ta->checked_w4 = local_checked;
    ta->ok = 1;
    return NULL;
}

int main(int argc, char **argv) {
    if (argc < 2) {
        fprintf(stderr, "Usage: %s <input.txt> [n_threads]\n", argv[0]);
        return 2;
    }
    init_f8();
    int n_threads = (argc >= 3) ? atoi(argv[2]) : 8;
    if (n_threads < 1) n_threads = 1;
    if (n_threads > 16) n_threads = 16;

    FILE *fp = fopen(argv[1], "r");
    if (!fp) { perror("fopen"); return 2; }
    if (fscanf(fp, "%d %d %d %d", &g_n, &g_k, &g_r, &g_max_w) != 4) return 2;
    if (g_n > 127 || g_r > 21 || g_k > 21 || g_max_w > 7) {
        fprintf(stderr, "Unsupported dims n=%d k=%d r=%d max_w=%d\n", g_n, g_k, g_r, g_max_w);
        return 2;
    }

    uint8_t G0[21][128], G1[21][128];
    for (int i = 0; i < g_r; i++)
        for (int j = 0; j < g_n; j++) {
            int v; if (fscanf(fp, "%d", &v) != 1) return 2;
            G0[i][j] = (uint8_t)v;
        }
    for (int i = 0; i < g_k; i++)
        for (int j = 0; j < g_n; j++) {
            int v; if (fscanf(fp, "%d", &v) != 1) return 2;
            G1[i][j] = (uint8_t)v;
        }
    fclose(fp);

    memset(S0, 0, sizeof(S0));
    memset(S1, 0, sizeof(S1));
    for (int c = 1; c <= 7; c++) {
        for (int j = 0; j < g_n; j++) {
            uint64_t v0 = 0, v1 = 0;
            for (int i = 0; i < g_r; i++) v0 |= ((uint64_t)MUL8[c][G0[i][j]]) << (3 * i);
            for (int i = 0; i < g_k; i++) v1 |= ((uint64_t)MUL8[c][G1[i][j]]) << (3 * i);
            S0[c][j] = v0;
            S1[c][j] = v1;
        }
    }

    HT = (Entry *)calloc(HT_SIZE, sizeof(Entry));
    if (!HT) { fprintf(stderr, "OOM\n"); return 2; }

    /* Step 1: Enumerate all canonical weight 1..min(3, max_w) vectors */
    int w_build = (g_max_w < 3) ? g_max_w : 3;
    for (int i = 0; i < g_n && !g_found; i++)
        ht_insert_and_check(S0[1][i], S1[1][i], 1, (uint8_t)i);

    if (w_build >= 2) {
        for (int i = 0; i < g_n - 1 && !g_found; i++)
            for (int j = i + 1; j < g_n && !g_found; j++)
                for (int v1 = 1; v1 <= 7 && !g_found; v1++)
                    ht_insert_and_check(S0[1][i] ^ S0[v1][j], S1[1][i] ^ S1[v1][j], 2, (uint8_t)j);
    }

    if (w_build >= 3) {
        for (int i = 0; i < g_n - 2 && !g_found; i++)
            for (int j = i + 1; j < g_n - 1 && !g_found; j++)
                for (int v1 = 1; v1 <= 7 && !g_found; v1++) {
                    uint64_t s0_ij = S0[1][i] ^ S0[v1][j];
                    uint64_t s1_ij = S1[1][i] ^ S1[v1][j];
                    for (int l = j + 1; l < g_n && !g_found; l++)
                        for (int v2 = 1; v2 <= 7 && !g_found; v2++)
                            ht_insert_and_check(s0_ij ^ S0[v2][l], s1_ij ^ S1[v2][l], 3, (uint8_t)l);
                }
    }

    /* Step 2: If max_w == 7 and not found yet, stream weight-4 vectors across pthreads! */
    if (!g_found && g_max_w == 7) {
        pthread_t th[16];
        ThreadArg args[16];
        for (int t = 0; t < n_threads; t++) {
            args[t].tid = t;
            args[t].n_threads = n_threads;
            args[t].checked_w4 = 0;
            args[t].ok = 0;
            int rc = pthread_create(&th[t], NULL, worker_w4, &args[t]);
            if (rc != 0) {
                fprintf(stderr, "FATAL: pthread_create failed (t=%d rc=%d)\n", t, rc);
                free(HT);
                return 3;
            }
        }
        uint64_t total_checked = 0;
        for (int t = 0; t < n_threads; t++) {
            int rc = pthread_join(th[t], NULL);
            if (rc != 0 || !args[t].ok) {
                fprintf(stderr, "FATAL: worker %d failed (join_rc=%d ok=%d)\n", t, rc, args[t].ok);
                free(HT);
                return 3;
            }
            total_checked += args[t].checked_w4;
        }
        uint64_t expected_w4 = comb4(g_n - 3) * 343ULL;
        if (!g_found && total_checked != expected_w4) {
            fprintf(stderr, "FATAL: incomplete w4 coverage %llu != %llu\n",
                    (unsigned long long)total_checked, (unsigned long long)expected_w4);
            free(HT);
            return 3;
        }
    }

    free(HT);
    if (g_found) {
        printf("FOUND weight_le=%d\n", g_found_w);
        return 1;
    }
    printf("PASS NONE_UP_TO %d (ht_used=%llu)\n", g_max_w, (unsigned long long)g_ht_used);
    return 0;
}
