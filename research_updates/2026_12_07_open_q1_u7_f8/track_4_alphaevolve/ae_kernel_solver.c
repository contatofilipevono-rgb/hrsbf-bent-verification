/*
 * ae_kernel_solver.c — Ultra-fast bit-sliced F_8 nonlinear kernel solver & LNS engine.
 *
 * Compiles natively on Windows (ziglang cc -O3) and Linux (gcc -O3 -march=native -pthread).
 *
 * Modes (argv[1]):
 *   harvest <threads> <max_solutions> <sa_restarts> <sa_steps> <want_even> <max_wt> <seed>
 *     Reads M (m x n over F_8, n <= 128) from stdin:
 *       m n
 *       m lines of n ints in 0..7
 *     Computes exact linear kernel K_lin(M) of dimension D.
 *     If D <= 9 (exhaustive <= 19,173,961 proj vectors): runs exact exhaustive search
 *       over all projective lines in K_lin(M) across <threads> threads!
 *     Otherwise: runs multi-threaded bit-sliced Simulated Annealing + Tabu + WalkSAT
 *       with mixed weight targets to harvest up to <max_solutions> distinct valid
 *       vectors v in K_lin(M) \ rowspace(M) satisfying:
 *         sum_i M[a,i] * v_i^6 = 0  for all a in 0..m-1,  and  wt(v)%2 == (want_even ? 0 : 1).
 *     Outputs:
 *       DIM_K <D> EXHAUSTIVE <0|1> FOUND <cnt>
 *       followed by <cnt> lines of n ints in 0..7 (each normalized so first nonzero is 1).
 *
 *   self_test
 *     Verifies bit-sliced F_8 arithmetic (mul, sq, pow4, pow6, dot) against table lookup.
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
#define MAX_M 64
#define MAX_SOL 4096

/* ---------- Bit-sliced F_8 vector of length <= 128 ---------- */
typedef struct {
    uint64_t b0[2];
    uint64_t b1[2];
    uint64_t b2[2];
} F8Vec;

static uint8_t MUL8[8][8];
static uint8_t INV8[8];
static uint8_t POW8[8][8];

static void init_f8_tables(void) {
    int exp[16], lg[8];
    int x = 1;
    for (int i = 0; i < 7; i++) {
        exp[i] = x;
        lg[x] = i;
        x <<= 1;
        if (x & 8) x ^= 0xB;
    }
    for (int a = 0; a < 8; a++) {
        for (int b = 0; b < 8; b++) {
            MUL8[a][b] = (a && b) ? (uint8_t)exp[(lg[a] + lg[b]) % 7] : 0;
        }
    }
    INV8[0] = 0;
    for (int a = 1; a < 8; a++) INV8[a] = (uint8_t)exp[(7 - lg[a]) % 7];
    for (int a = 0; a < 8; a++) {
        POW8[a][0] = 1;
        for (int e = 1; e <= 7; e++) POW8[a][e] = MUL8[POW8[a][e - 1]][a];
    }
}

static inline int popcnt64(uint64_t x) {
    return __builtin_popcountll(x);
}

static inline void vec_from_bytes(F8Vec *v, const uint8_t *arr, int n) {
    memset(v, 0, sizeof(*v));
    for (int i = 0; i < n; i++) {
        uint8_t x = arr[i];
        int w = i >> 6;
        uint64_t bit = 1ULL << (i & 63);
        if (x & 1) v->b0[w] |= bit;
        if (x & 2) v->b1[w] |= bit;
        if (x & 4) v->b2[w] |= bit;
    }
}

static inline void vec_to_bytes(uint8_t *arr, const F8Vec *v, int n) {
    for (int i = 0; i < n; i++) {
        int w = i >> 6;
        int sh = i & 63;
        uint8_t x = (uint8_t)(((v->b0[w] >> sh) & 1ULL)
                            | (((v->b1[w] >> sh) & 1ULL) << 1)
                            | (((v->b2[w] >> sh) & 1ULL) << 2));
        arr[i] = x;
    }
}

static inline void vec_xor_inplace(F8Vec *dst, const F8Vec *src, int nwords) {
    for (int w = 0; w < nwords; w++) {
        dst->b0[w] ^= src->b0[w];
        dst->b1[w] ^= src->b1[w];
        dst->b2[w] ^= src->b2[w];
    }
}

/* Compute r = a * b elementwise over F_8 */
static inline void vec_mul(F8Vec *r, const F8Vec *a, const F8Vec *b, int nwords) {
    for (int w = 0; w < nwords; w++) {
        uint64_t a0 = a->b0[w], a1 = a->b1[w], a2 = a->b2[w];
        uint64_t b0 = b->b0[w], b1 = b->b1[w], b2 = b->b2[w];
        uint64_t p0 = a0 & b0;
        uint64_t p1 = (a0 & b1) ^ (a1 & b0);
        uint64_t p2 = (a0 & b2) ^ (a1 & b1) ^ (a2 & b0);
        uint64_t p3 = (a1 & b2) ^ (a2 & b1);
        uint64_t p4 = a2 & b2;
        r->b0[w] = p0 ^ p3;
        r->b1[w] = p1 ^ p3 ^ p4;
        r->b2[w] = p2 ^ p4;
    }
}

/* Compute v^6 = v^4 * v^2 elementwise over F_8 */
static inline void vec_pow6(F8Vec *r, const F8Vec *v, int nwords) {
    for (int w = 0; w < nwords; w++) {
        uint64_t v0 = v->b0[w], v1 = v->b1[w], v2 = v->b2[w];
        /* v^2 = (v0, v2, v1^v2) ; v^4 = (v0, v1^v2, v1) */
        uint64_t a0 = v0, a1 = v1 ^ v2, a2 = v1;
        uint64_t b0 = v0, b1 = v2,      b2 = v1 ^ v2;
        uint64_t p0 = a0 & b0;
        uint64_t p1 = (a0 & b1) ^ (a1 & b0);
        uint64_t p2 = (a0 & b2) ^ (a1 & b1) ^ (a2 & b0);
        uint64_t p3 = (a1 & b2) ^ (a2 & b1);
        uint64_t p4 = a2 & b2;
        r->b0[w] = p0 ^ p3;
        r->b1[w] = p1 ^ p3 ^ p4;
        r->b2[w] = p2 ^ p4;
    }
}

/* Scalar dot product sum_i a_i * b_i in F_8 (returns 0..7) */
static inline uint8_t vec_dot(const F8Vec *a, const F8Vec *b, int nwords) {
    uint64_t acc0 = 0, acc1 = 0, acc2 = 0;
    for (int w = 0; w < nwords; w++) {
        uint64_t a0 = a->b0[w], a1 = a->b1[w], a2 = a->b2[w];
        uint64_t b0 = b->b0[w], b1 = b->b1[w], b2 = b->b2[w];
        uint64_t p0 = a0 & b0;
        uint64_t p1 = (a0 & b1) ^ (a1 & b0);
        uint64_t p2 = (a0 & b2) ^ (a1 & b1) ^ (a2 & b0);
        uint64_t p3 = (a1 & b2) ^ (a2 & b1);
        uint64_t p4 = a2 & b2;
        acc0 ^= p0 ^ p3;
        acc1 ^= p1 ^ p3 ^ p4;
        acc2 ^= p2 ^ p4;
    }
    return (uint8_t)((popcnt64(acc0) & 1)
                   | ((popcnt64(acc1) & 1) << 1)
                   | ((popcnt64(acc2) & 1) << 2));
}

static inline int vec_weight(const F8Vec *v, int nwords) {
    int wt = 0;
    for (int w = 0; w < nwords; w++) {
        wt += popcnt64(v->b0[w] | v->b1[w] | v->b2[w]);
    }
    return wt;
}

/* ---------- Exact F_8 RREF & Nullspace ---------- */
static int f8_rref(uint8_t *A, int rows, int cols, int *piv_out) {
    int r = 0;
    for (int c = 0; c < cols && r < rows; c++) {
        int p = -1;
        for (int i = r; i < rows; i++) {
            if (A[i * cols + c]) { p = i; break; }
        }
        if (p < 0) continue;
        if (p != r) {
            for (int j = 0; j < cols; j++) {
                uint8_t tmp = A[r * cols + j];
                A[r * cols + j] = A[p * cols + j];
                A[p * cols + j] = tmp;
            }
        }
        uint8_t inv = INV8[A[r * cols + c]];
        for (int j = c; j < cols; j++) A[r * cols + j] = MUL8[inv][A[r * cols + j]];
        for (int i = 0; i < rows; i++) {
            if (i == r) continue;
            uint8_t factor = A[i * cols + c];
            if (!factor) continue;
            for (int j = c; j < cols; j++) {
                A[i * cols + j] ^= MUL8[factor][A[r * cols + j]];
            }
        }
        if (piv_out) piv_out[r] = c;
        r++;
    }
    return r;
}

/* Build linear kernel K_lin(M) = {v : sum_i M[a,i]^4 M[b,i]^2 v_i = 0 for all a,b} */
static int build_linear_kernel(const uint8_t M[MAX_M][MAX_N], int m, int n, uint8_t K[MAX_N][MAX_N]) {
    int hrows = m * m;
    uint8_t *H = (uint8_t *)calloc((size_t)hrows * n, 1);
    int idx = 0;
    for (int a = 0; a < m; a++) {
        for (int b = 0; b < m; b++) {
            for (int j = 0; j < n; j++) {
                H[idx * n + j] = MUL8[POW8[M[a][j]][4]][POW8[M[b][j]][2]];
            }
            idx++;
        }
    }
    int piv[MAX_N];
    int rk = f8_rref(H, hrows, n, piv);
    uint8_t is_piv[MAX_N];
    memset(is_piv, 0, sizeof(is_piv));
    for (int i = 0; i < rk; i++) is_piv[piv[i]] = 1;
    int D = 0;
    for (int f = 0; f < n; f++) {
        if (is_piv[f]) continue;
        memset(K[D], 0, n);
        K[D][f] = 1;
        for (int i = 0; i < rk; i++) K[D][piv[i]] = H[i * n + f];
        D++;
    }
    free(H);
    return D;
}

/* Check if v is in rowspace(M_rref) */
static int in_rowspace(const uint8_t *M_rref, int rkM, const int *pivM, int n, const uint8_t *v) {
    uint8_t tmp[MAX_N];
    memcpy(tmp, v, n);
    for (int i = 0; i < rkM; i++) {
        uint8_t c = tmp[pivM[i]];
        if (!c) continue;
        const uint8_t *row = M_rref + i * n;
        for (int j = pivM[i]; j < n; j++) tmp[j] ^= MUL8[c][row[j]];
    }
    for (int j = 0; j < n; j++) if (tmp[j]) return 0;
    return 1;
}

/* ---------- Shared Search Context ---------- */
static int G_m, G_n, G_nwords, G_D, G_want_even, G_max_sol, G_max_wt;
static int G_sa_restarts, G_sa_steps;
static uint8_t G_M[MAX_M][MAX_N];
static uint8_t G_M_rref[MAX_M * MAX_N];
static int G_pivM[MAX_N], G_rkM;
static F8Vec G_Mvec[MAX_M];
static uint8_t G_K[MAX_N][MAX_N];
/* Precomputed scalar multiples G_Kmul[j][c] = c * K[j] for c = 0..7 */
static F8Vec G_Kmul[MAX_N][8];

/* Thread-safe solution store (hash dedup) */
static uint8_t G_sols[MAX_SOL][MAX_N];
static uint64_t G_sol_hash[MAX_SOL];
static volatile int G_nsols = 0;

#ifdef _WIN32
static CRITICAL_SECTION G_lock;
static inline void lock_sols(void) { EnterCriticalSection(&G_lock); }
static inline void unlock_sols(void) { LeaveCriticalSection(&G_lock); }
#else
static pthread_mutex_t G_lock = PTHREAD_MUTEX_INITIALIZER;
static inline void lock_sols(void) { pthread_mutex_lock(&G_lock); }
static inline void unlock_sols(void) { pthread_mutex_unlock(&G_lock); }
#endif

static uint64_t hash_vec(const uint8_t *v, int n) {
    uint64_t h = 14695981039346656037ULL;
    for (int i = 0; i < n; i++) {
        h ^= v[i];
        h *= 1099511628211ULL;
    }
    return h;
}

static void record_solution(const F8Vec *v) {
    uint8_t arr[MAX_N];
    vec_to_bytes(arr, v, G_n);
    int first = -1;
    for (int i = 0; i < G_n; i++) { if (arr[i]) { first = i; break; } }
    if (first < 0) return;
    uint8_t inv = INV8[arr[first]];
    for (int i = first; i < G_n; i++) arr[i] = MUL8[inv][arr[i]];
    if (in_rowspace(G_M_rref, G_rkM, G_pivM, G_n, arr)) return;
    uint64_t h = hash_vec(arr, G_n);

    lock_sols();
    if (G_nsols < G_max_sol) {
        int dup = 0;
        for (int i = 0; i < G_nsols; i++) {
            if (G_sol_hash[i] == h && memcmp(G_sols[i], arr, G_n) == 0) {
                dup = 1;
                break;
            }
        }
        if (!dup) {
            memcpy(G_sols[G_nsols], arr, G_n);
            G_sol_hash[G_nsols] = h;
            G_nsols++;
        }
    }
    unlock_sols();
}

/* Fast exact check of v in K_lin(M) */
static inline int is_valid_exact(const F8Vec *v) {
    int wt = vec_weight(v, G_nwords);
    if (wt == 0) return 0;
    if ((wt & 1) != (G_want_even ? 0 : 1)) return 0;
    if (G_max_wt > 0 && wt > G_max_wt) return 0;
    F8Vec v6;
    vec_pow6(&v6, v, G_nwords);
    for (int a = 0; a < G_m; a++) {
        if (vec_dot(&G_Mvec[a], &v6, G_nwords) != 0) return 0;
    }
    return 1;
}

/* Energy for SA: number of nonzero bits in the 3*m syndrome + parity penalty + optional weight penalty */
static inline int compute_energy(const F8Vec *v, int wt_target, int wt_pen_shift, int *exact_out) {
    int wt = vec_weight(v, G_nwords);
    if (wt == 0) { *exact_out = 0; return 1000; }
    F8Vec v6;
    vec_pow6(&v6, v, G_nwords);
    int syn_bits = 0;
    for (int a = 0; a < G_m; a++) {
        uint8_t d = vec_dot(&G_Mvec[a], &v6, G_nwords);
        if (d) {
            /* popcount of 3-bit value d */
            syn_bits += (d & 1) + ((d >> 1) & 1) + ((d >> 2) & 1);
        }
    }
    int par_err = ((wt & 1) != (G_want_even ? 0 : 1)) ? 1 : 0;
    *exact_out = (syn_bits == 0 && par_err == 0 && (G_max_wt <= 0 || wt <= G_max_wt));
    int e = syn_bits * 4 + par_err * 2;
    if (wt_target > 0 && wt > wt_target) {
        e += ((wt - wt_target) >> wt_pen_shift);
    }
    return e;
}

/* ---------- xoshiro256** PRNG ---------- */
typedef struct { uint64_t s[4]; } Rng;
static inline uint64_t rotl64(const uint64_t x, int k) { return (x << k) | (x >> (64 - k)); }
static inline uint64_t rng_next(Rng *r) {
    const uint64_t res = rotl64(r->s[1] * 5, 7) * 9;
    const uint64_t t = r->s[1] << 17;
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

/* ---------- Exhaustive Worker (for D <= 9) ---------- */
typedef struct {
    int tid;
    int nthreads;
    uint64_t seed;
} WorkerArg;

static void run_exhaustive_range(int tid, int nthreads) {
    /* Enumerate lead in 0..D-1, rem = D-1-lead. Total for lead is 8^rem. */
    for (int lead = 0; lead < G_D; lead++) {
        int rem = G_D - 1 - lead;
        uint64_t total = 1ULL << (3 * rem);
        if (rem == 0) {
            if (tid == 0) {
                F8Vec v = G_Kmul[lead][1];
                if (is_valid_exact(&v)) record_solution(&v);
            }
            continue;
        }
        /* Split outer coordinate or flat range across threads */
        uint64_t chunk = (total + nthreads - 1) / nthreads;
        uint64_t lo = (uint64_t)tid * chunk;
        uint64_t hi = lo + chunk;
        if (hi > total) hi = total;
        if (lo >= hi) continue;

        /* Incremental counter traversal for O(1) amortized XOR per step! */
        uint8_t c[12];
        F8Vec v = G_Kmul[lead][1];
        for (int j = 0; j < rem; j++) {
            c[j] = (uint8_t)((lo >> (3 * j)) & 7ULL);
            if (c[j]) vec_xor_inplace(&v, &G_Kmul[lead + 1 + j][c[j]], G_nwords);
        }
        for (uint64_t idx = lo; idx < hi; idx++) {
            if (G_nsols >= G_max_sol) return;
            if (is_valid_exact(&v)) record_solution(&v);
            if (idx + 1 == hi) break;
            /* Increment base-8 counter c[0..rem-1] */
            for (int j = 0; j < rem; j++) {
                uint8_t oldc = c[j];
                uint8_t newc = (uint8_t)((oldc + 1) & 7);
                c[j] = newc;
                uint8_t diff = oldc ^ newc;
                vec_xor_inplace(&v, &G_Kmul[lead + 1 + j][diff], G_nwords);
                if (newc != 0) break;
            }
        }
    }
}

/* ---------- SA + Tabu + Weight-Biased Worker (for D >= 10) ---------- */
static void run_sa_worker(int tid, int nthreads, uint64_t base_seed) {
    Rng rng;
    rng_seed(&rng, base_seed ^ ((uint64_t)(tid + 1) * 0x517cc1b727220a95ULL));

    /* First, thread 0 checks all 1-sparse and 2-sparse combinations of basis vectors */
    if (tid == 0) {
        for (int i = 0; i < G_D && G_nsols < G_max_sol; i++) {
            if (is_valid_exact(&G_Kmul[i][1])) record_solution(&G_Kmul[i][1]);
            for (int j = i + 1; j < G_D && G_nsols < G_max_sol; j++) {
                for (int c = 1; c < 8; c++) {
                    F8Vec v = G_Kmul[i][1];
                    vec_xor_inplace(&v, &G_Kmul[j][c], G_nwords);
                    if (is_valid_exact(&v)) record_solution(&v);
                }
            }
        }
    }

    int my_restarts = (G_sa_restarts + nthreads - 1) / nthreads;
    int D = G_D;
    uint8_t coeff[MAX_N];

    for (int rep = 0; rep < my_restarts && G_nsols < G_max_sol; rep++) {
        /* Diversify search regime across restarts:
         * 40%: unconstrained SA (finds dense/medium solutions fast)
         * 30%: low-weight biased SA (target wt 9..21, finds sparse geometric/conic/line solutions!)
         * 30%: sparse-initialized WalkSAT/greedy descent + random kicks
         */
        int mode = (rep + tid) % 10;
        int wt_target = 0;
        int wt_shift = 2;
        if (G_max_wt > 0) {
            wt_target = G_max_wt;
            wt_shift = 1;
        } else if (mode >= 4 && mode <= 6) {
            static const int targets[3] = {11, 17, 25};
            wt_target = targets[mode - 4];
            wt_shift = 2;
        }

        F8Vec v;
        memset(&v, 0, sizeof(v));
        memset(coeff, 0, D);

        if (mode >= 4) {
            /* Sparse init: 2..5 random basis vectors */
            int sp = 2 + (int)(rng_next(&rng) % (uint64_t)(D < 5 ? D : 4));
            for (int s = 0; s < sp; s++) {
                int j = (int)(rng_next(&rng) % (uint64_t)D);
                uint8_t c = (uint8_t)(1 + (rng_next(&rng) % 7));
                uint8_t diff = coeff[j] ^ c;
                coeff[j] = c;
                vec_xor_inplace(&v, &G_Kmul[j][diff], G_nwords);
            }
        } else {
            /* Dense random init */
            for (int j = 0; j < D; j++) {
                uint8_t c = (uint8_t)(rng_next(&rng) & 7);
                coeff[j] = c;
                if (c) vec_xor_inplace(&v, &G_Kmul[j][c], G_nwords);
            }
        }

        int exact = 0;
        int E = compute_energy(&v, wt_target, wt_shift, &exact);
        if (exact) {
            record_solution(&v);
            continue;
        }

        /* SA temperature schedule: T from 6.0 down to 0.35 */
        double T0 = (mode >= 7) ? 2.5 : 5.5;
        double T1 = 0.25;
        double ratio = pow(T1 / T0, 1.0 / (double)(G_sa_steps > 1 ? G_sa_steps : 1));
        double T = T0;

        int hits_this_rep = 0;
        for (int step = 0; step < G_sa_steps && G_nsols < G_max_sol; step++) {
            /* Occasionally try a 2-coord move to escape local basins */
            int two_move = ((rng_next(&rng) & 7) == 0) && (D >= 2);
            int j1 = (int)(rng_next(&rng) % (uint64_t)D);
            uint8_t d1 = (uint8_t)(1 + (rng_next(&rng) % 7));
            int j2 = 0;
            uint8_t d2 = 0;

            F8Vec v_new = v;
            vec_xor_inplace(&v_new, &G_Kmul[j1][d1], G_nwords);
            if (two_move) {
                j2 = (int)(rng_next(&rng) % (uint64_t)D);
                if (j2 != j1) {
                    d2 = (uint8_t)(1 + (rng_next(&rng) % 7));
                    vec_xor_inplace(&v_new, &G_Kmul[j2][d2], G_nwords);
                } else {
                    two_move = 0;
                }
            }

            int ex_new = 0;
            int E_new = compute_energy(&v_new, wt_target, wt_shift, &ex_new);
            int dE = E_new - E;

            int accept = 0;
            if (dE <= 0) {
                accept = 1;
            } else {
                double prob = exp(-(double)dE / T);
                double u = (double)(rng_next(&rng) >> 11) * (1.0 / 9007199254740992.0);
                if (u < prob) accept = 1;
            }

            if (accept) {
                v = v_new;
                E = E_new;
                coeff[j1] ^= d1;
                if (two_move) coeff[j2] ^= d2;
                if (ex_new) {
                    record_solution(&v);
                    hits_this_rep++;
                    /* Kick to a nearby point to harvest multiple distinct solutions or exit */
                    if (hits_this_rep >= 3) break;
                    int kj = (int)(rng_next(&rng) % (uint64_t)D);
                    uint8_t kd = (uint8_t)(1 + (rng_next(&rng) % 7));
                    vec_xor_inplace(&v, &G_Kmul[kj][kd], G_nwords);
                    coeff[kj] ^= kd;
                    E = compute_energy(&v, wt_target, wt_shift, &ex_new);
                }
            }
            T *= ratio;
        }
    }
}

static int G_is_exhaustive = 0;

#ifdef _WIN32
static DWORD WINAPI worker_entry(LPVOID argp) {
    WorkerArg *a = (WorkerArg *)argp;
    if (G_is_exhaustive) run_exhaustive_range(a->tid, a->nthreads);
    else run_sa_worker(a->tid, a->nthreads, a->seed);
    return 0;
}
#else
static void *worker_entry(void *argp) {
    WorkerArg *a = (WorkerArg *)argp;
    if (G_is_exhaustive) run_exhaustive_range(a->tid, a->nthreads);
    else run_sa_worker(a->tid, a->nthreads, a->seed);
    return NULL;
}
#endif

static int run_self_test(void) {
    int n = 73;
    int nwords = (n + 63) / 64;
    uint8_t a[MAX_N], b[MAX_N], out[MAX_N];
    Rng rng;
    rng_seed(&rng, 12345);
    for (int trial = 0; trial < 200; trial++) {
        for (int i = 0; i < n; i++) {
            a[i] = (uint8_t)(rng_next(&rng) & 7);
            b[i] = (uint8_t)(rng_next(&rng) & 7);
        }
        F8Vec va, vb, vm, v6;
        vec_from_bytes(&va, a, n);
        vec_from_bytes(&vb, b, n);
        vec_mul(&vm, &va, &vb, nwords);
        vec_to_bytes(out, &vm, n);
        for (int i = 0; i < n; i++) {
            if (out[i] != MUL8[a[i]][b[i]]) {
                fprintf(stderr, "MUL FAIL at %d: %d != %d\n", i, out[i], MUL8[a[i]][b[i]]);
                return 1;
            }
        }
        vec_pow6(&v6, &va, nwords);
        vec_to_bytes(out, &v6, n);
        for (int i = 0; i < n; i++) {
            uint8_t exp6 = a[i] ? POW8[a[i]][6] : 0;
            if (out[i] != exp6) {
                fprintf(stderr, "POW6 FAIL at %d (a=%d): %d != %d\n", i, a[i], out[i], exp6);
                return 1;
            }
        }
        uint8_t dot = vec_dot(&va, &vb, nwords);
        uint8_t ref = 0;
        for (int i = 0; i < n; i++) ref ^= MUL8[a[i]][b[i]];
        if (dot != ref) {
            fprintf(stderr, "DOT FAIL: %d != %d\n", dot, ref);
            return 1;
        }
    }
    printf("SELF_TEST_PASS (200 random F_8^73 trials: mul, pow6, dot)\n");
    return 0;
}

int main(int argc, char **argv) {
    init_f8_tables();
    if (argc >= 2 && strcmp(argv[1], "self_test") == 0) {
        return run_self_test();
    }
    if (argc < 9 || strcmp(argv[1], "harvest") != 0) {
        fprintf(stderr, "Usage: %s harvest <threads> <max_sol> <sa_restarts> <sa_steps> <want_even> <max_wt> <seed>\n", argv[0]);
        return 1;
    }
    int nthreads = atoi(argv[2]);
    if (nthreads < 1) nthreads = 1;
    if (nthreads > 64) nthreads = 64;
    G_max_sol = atoi(argv[3]);
    if (G_max_sol > MAX_SOL) G_max_sol = MAX_SOL;
    G_sa_restarts = atoi(argv[4]);
    G_sa_steps = atoi(argv[5]);
    G_want_even = atoi(argv[6]);
    G_max_wt = atoi(argv[7]);
    uint64_t seed = (uint64_t)strtoull(argv[8], NULL, 10);

    if (scanf("%d %d", &G_m, &G_n) != 2) return 1;
    if (G_m > MAX_M || G_n > MAX_N) {
        fprintf(stderr, "Dimensions out of bounds: m=%d n=%d\n", G_m, G_n);
        return 1;
    }
    G_nwords = (G_n + 63) / 64;
    for (int i = 0; i < G_m; i++) {
        for (int j = 0; j < G_n; j++) {
            int val;
            if (scanf("%d", &val) != 1) return 1;
            G_M[i][j] = (uint8_t)val;
            G_M_rref[i * G_n + j] = (uint8_t)val;
        }
        vec_from_bytes(&G_Mvec[i], G_M[i], G_n);
    }
    G_rkM = f8_rref(G_M_rref, G_m, G_n, G_pivM);
    G_D = build_linear_kernel(G_M, G_m, G_n, G_K);

    for (int j = 0; j < G_D; j++) {
        uint8_t tmp[MAX_N];
        for (int c = 0; c < 8; c++) {
            for (int i = 0; i < G_n; i++) tmp[i] = MUL8[c][G_K[j][i]];
            vec_from_bytes(&G_Kmul[j][c], tmp, G_n);
        }
    }

    G_nsols = 0;
    G_is_exhaustive = (G_D <= 9);

    if (G_D > 0) {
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
    }

    printf("DIM_K %d EXHAUSTIVE %d FOUND %d\n", G_D, G_is_exhaustive, G_nsols);
    for (int i = 0; i < G_nsols; i++) {
        for (int j = 0; j < G_n; j++) {
            if (j) putchar(' ');
            printf("%d", (int)G_sols[i][j]);
        }
        putchar('\n');
    }
    return 0;
}
