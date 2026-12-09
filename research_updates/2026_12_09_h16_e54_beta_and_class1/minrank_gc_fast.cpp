// minrank_gc_fast.cpp -- Ultra-fast OpenMP Goubin-Courtois Kernel-Sampling MinRank Detector over GF(2)
// Input binary:
//   int32 m, k, n, t, n_trials
//   For l = 0..m-1, i = 0..k-1: uint64 row_mask (bits 0..n-1 of B_l[i, :])
// Runs n_trials random kernel samples x_1..x_t in F_2^k, solves x_s^T (sum_l c_l B_l) = 0 for c != 0 in F_2^m,
// and records the minimum rank r = rank(sum_l c_l B_l) found along with the winning c bitmasks!

#include <algorithm>
#include <chrono>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <iostream>
#include <vector>
#ifdef _OPENMP
#include <omp.h>
#endif

using u64 = uint64_t;

struct Row2 {
    u64 lo = 0, hi = 0;
    inline bool is_zero() const { return (lo | hi) == 0; }
    inline int lead() const {
        if (hi) return 64 + (63 - __builtin_clzll(hi));
        if (lo) return 63 - __builtin_clzll(lo);
        return -1;
    }
    inline void set_bit(int b) {
        if (b < 64) lo |= (1ULL << b);
        else hi |= (1ULL << (b - 64));
    }
    inline bool test_bit(int b) const {
        return (b < 64) ? ((lo >> b) & 1ULL) : ((hi >> (b - 64)) & 1ULL);
    }
    inline void xor_with(const Row2& o) { lo ^= o.lo; hi ^= o.hi; }
};

static inline u64 splitmix64(u64& s) {
    u64 z = (s += 0x9e3779b97f4a7c15ULL);
    z = (z ^ (z >> 30)) * 0xbf58476d1ce4e5b9ULL;
    z = (z ^ (z >> 27)) * 0x94d049bb133111ebULL;
    return z ^ (z >> 31);
}

static int mat_rank_u64(const u64* rows, int k) {
    u64 piv[64];
    int rk = 0;
    for (int i = 0; i < k; ++i) {
        u64 v = rows[i];
        for (int p = 0; p < rk && v; ++p) {
            u64 b = piv[p];
            int msb = 63 - __builtin_clzll(b);
            if ((v >> msb) & 1ULL) v ^= b;
        }
        if (v) {
            // Keep piv sorted by msb descending for fast reduction
            int pos = rk;
            int vmsb = 63 - __builtin_clzll(v);
            while (pos > 0 && (63 - __builtin_clzll(piv[pos - 1])) < vmsb) {
                piv[pos] = piv[pos - 1];
                pos--;
            }
            piv[pos] = v;
            rk++;
        }
    }
    return rk;
}

int main(int argc, char** argv) {
    if (argc < 2) {
        std::cerr << "Usage: " << argv[0] << " <B_mats.bin>\n";
        return 1;
    }
    auto t0 = std::chrono::steady_clock::now();
    FILE* f = fopen(argv[1], "rb");
    if (!f) { perror("fopen"); return 1; }
    int32_t hdr[5];
    if (fread(hdr, sizeof(int32_t), 5, f) != 5) return 2;
    int m = hdr[0], k = hdr[1], n = hdr[2], t = hdr[3], n_trials = hdr[4];
    if (m > 128 || k > 64 || n > 64) {
        std::cerr << "Unsupported dims m=" << m << " k=" << k << " n=" << n << "\n";
        return 3;
    }
    std::vector<u64> B((size_t)m * k);
    if (fread(B.data(), sizeof(u64), (size_t)m * k, f) != (size_t)m * k) return 4;
    fclose(f);

    // Pre-transpose into T[i * n + j] = Row2 over l in 0..m-1 (so x^T B_l[:, j] is fast XOR of k rows!)
    // Actually faster: for each (i in 0..k-1, j in 0..n-1), bit l is B[l*k + i] bit j.
    std::vector<Row2> T((size_t)k * n);
    for (int l = 0; l < m; ++l) {
        for (int i = 0; i < k; ++i) {
            u64 w = B[(size_t)l * k + i];
            while (w) {
                int j = __builtin_ctzll(w);
                T[(size_t)i * n + j].set_bit(l);
                w &= (w - 1);
            }
        }
    }

    // 1. Check individual rows and all pairs first!
    int min_single = 999, min_pair = 999;
    for (int l = 0; l < m; ++l) {
        int r = mat_rank_u64(&B[(size_t)l * k], k);
        if (r < min_single) min_single = r;
    }
    u64 tmp_mat[64];
    for (int l1 = 0; l1 < m; ++l1) {
        for (int l2 = l1 + 1; l2 < m; ++l2) {
            for (int i = 0; i < k; ++i) tmp_mat[i] = B[(size_t)l1 * k + i] ^ B[(size_t)l2 * k + i];
            int r = mat_rank_u64(tmp_mat, k);
            if (r < min_pair) min_pair = r;
        }
    }

    // 2. Goubin-Courtois kernel sampling across OpenMP threads!
    int global_best_r = 999;
    Row2 global_best_c;
    long long total_nonempty = 0;

    #pragma omp parallel reduction(+:total_nonempty)
    {
        int tid = 0;
        #ifdef _OPENMP
        tid = omp_get_thread_num();
        #endif
        u64 rng = 0x123456789abcdef0ULL ^ ((u64)(tid + 1) * 0x9e3779b97f4a7c15ULL);
        int local_best_r = 999;
        Row2 local_best_c;

        int piv_idx[128];
        Row2 piv_row[128];
        u64 comb[64];

        #pragma omp for schedule(static)
        for (int tr = 0; tr < n_trials; ++tr) {
            // Build t * n equations on m unknowns c_0..c_{m-1}
            memset(piv_idx, -1, sizeof(int) * m);
            int rk = 0;
            for (int s = 0; s < t; ++s) {
                u64 x = splitmix64(rng) & ((k == 64) ? ~0ULL : ((1ULL << k) - 1ULL));
                if (!x) x = 1ULL;
                for (int j = 0; j < n; ++j) {
                    Row2 eq;
                    u64 xm = x;
                    while (xm) {
                        int i = __builtin_ctzll(xm);
                        eq.xor_with(T[(size_t)i * n + j]);
                        xm &= (xm - 1);
                    }
                    // Insert eq into RREF
                    while (!eq.is_zero()) {
                        int ld = eq.lead();
                        int p = piv_idx[ld];
                        if (p >= 0) {
                            eq.xor_with(piv_row[p]);
                        } else {
                            piv_idx[ld] = rk;
                            piv_row[rk] = eq;
                            rk++;
                            break;
                        }
                    }
                    if (rk == m) goto next_trial;
                }
            }
            if (rk < m) {
                total_nonempty++;
                // Back-substitute pivots so we can read nullspace basis vectors!
                // Find up to 4 free variables (usually 1 or 2)
                // First put piv_row in reduced form (from lowest lead to highest)
                for (int p_col = 0; p_col < m; ++p_col) {
                    int pi = piv_idx[p_col];
                    if (pi < 0) continue;
                    for (int q_col = p_col + 1; q_col < m; ++q_col) {
                        int qi = piv_idx[q_col];
                        if (qi >= 0 && piv_row[qi].test_bit(p_col)) {
                            piv_row[qi].xor_with(piv_row[pi]);
                        }
                    }
                }
                int n_checked = 0;
                for (int fc = 0; fc < m && n_checked < 4; ++fc) {
                    if (piv_idx[fc] >= 0) continue;
                    n_checked++;
                    Row2 c;
                    c.set_bit(fc);
                    for (int pc = 0; pc < m; ++pc) {
                        int pi = piv_idx[pc];
                        if (pi >= 0 && piv_row[pi].test_bit(fc)) c.set_bit(pc);
                    }
                    memset(comb, 0, sizeof(u64) * k);
                    for (int l = 0; l < m; ++l) {
                        if (c.test_bit(l)) {
                            const u64* bl = &B[(size_t)l * k];
                            for (int i = 0; i < k; ++i) comb[i] ^= bl[i];
                        }
                    }
                    int r = mat_rank_u64(comb, k);
                    if (r < local_best_r) {
                        local_best_r = r;
                        local_best_c = c;
                    }
                }
            }
            next_trial:;
        }

        #pragma omp critical
        {
            if (local_best_r < global_best_r) {
                global_best_r = local_best_r;
                global_best_c = local_best_c;
            }
        }
    }

    double dt = std::chrono::duration<double>(std::chrono::steady_clock::now() - t0).count();
    printf("{\"m\":%d,\"k\":%d,\"n\":%d,\"t\":%d,\"trials\":%d,\"nonempty\":%lld,"
           "\"min_single\":%d,\"min_pair\":%d,\"best_gc_rank\":%d,"
           "\"best_c_hi\":\"0x%016llx\",\"best_c_lo\":\"0x%016llx\",\"time_s\":%.3f}\n",
           m, k, n, t, n_trials, total_nonempty,
           min_single, min_pair, global_best_r,
           (unsigned long long)global_best_c.hi, (unsigned long long)global_best_c.lo, dt);
    return 0;
}
