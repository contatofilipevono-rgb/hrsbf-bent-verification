// a13_55_gray_fast.cpp -- Exhaustive 2^30 Gray-Code OpenMP Census of Zak Column b = 0x55 (A13_55)!
// Input binary:
//   int32 n_orbs (32), n_free (30), n_piv (2), n_cols (<=64)
//   int32 free_idx[n_free], piv_idx[n_piv]
//   uint32 piv_mask[n_piv]  (30-bit mask of which free bits XOR into piv_idx[p])
//   int16 S_all[n_orbs * n_cols]  (S_j[c] = sum_{u in O_j} (-1)^{u . z_c})
//   int16 req_mod[n_cols]   (required modulus mask: e.g. 15 for div16, 31 for div32, 63 for div64, -1 for must==0)
// Runs all 2^30 Gray-code states across OpenMP threads, counts exact Rule-P survivors,
// records W(0) distribution, and prints JSON summary!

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

using u32 = uint32_t;
using u64 = uint64_t;

int main(int argc, char** argv) {
    if (argc < 2) {
        std::cerr << "Usage: " << argv[0] << " <a13_55.bin>\n";
        return 1;
    }
    auto t0 = std::chrono::steady_clock::now();
    FILE* f = fopen(argv[1], "rb");
    if (!f) { perror("fopen"); return 1; }
    int32_t hdr[4];
    if (fread(hdr, sizeof(int32_t), 4, f) != 4) return 2;
    int n_orbs = hdr[0], n_free = hdr[1], n_piv = hdr[2], n_cols = hdr[3];
    if (n_orbs != 32 || n_cols > 64) return 3;

    std::vector<int32_t> free_idx(n_free), piv_idx(n_piv);
    std::vector<u32> piv_mask(n_piv);
    if (fread(free_idx.data(), sizeof(int32_t), n_free, f) != (size_t)n_free) return 4;
    if (n_piv > 0 && fread(piv_idx.data(), sizeof(int32_t), n_piv, f) != (size_t)n_piv) return 4;
    if (n_piv > 0 && fread(piv_mask.data(), sizeof(u32), n_piv, f) != (size_t)n_piv) return 4;

    // Pad n_cols to multiple of 16 for tight auto-vectorization
    int n_pad = (n_cols + 15) & ~15;
    std::vector<int16_t> S2(n_orbs * n_pad, 0);   // 2 * S_j[c]
    std::vector<int16_t> W0_base(n_pad, 0);       // sum_j S_j[c] (x = 0 state)
    std::vector<int16_t> req_mod(n_pad, 0);
    {
        std::vector<int16_t> S_raw(n_orbs * n_cols);
        std::vector<int16_t> r_raw(n_cols);
        if (fread(S_raw.data(), sizeof(int16_t), n_orbs * n_cols, f) != (size_t)(n_orbs * n_cols)) return 5;
        if (fread(r_raw.data(), sizeof(int16_t), n_cols, f) != (size_t)n_cols) return 5;
        for (int j = 0; j < n_orbs; ++j) {
            for (int c = 0; c < n_cols; ++c) {
                int16_t v = S_raw[j * n_cols + c];
                S2[j * n_pad + c] = (int16_t)(2 * v);
                W0_base[c] = (int16_t)(W0_base[c] + v);
            }
        }
        for (int c = 0; c < n_cols; ++c) req_mod[c] = r_raw[c];
    }
    fclose(f);

    // Precompute delta vector for flipping free bit k:
    // Note: when free bit k flips, its own orbit flips AND any pivot p with (piv_mask[p] >> k) & 1 flips!
    // Because orbits have signs depending on current bit value, we track current 32-bit state `orb_bits`!
    // Split top `HI_BITS = 8` (256 chunks) across OpenMP threads; inner Gray code over `LO_BITS = n_free - HI_BITS`!
    const int HI_BITS = 8;
    const int LO_BITS = n_free - HI_BITS;
    const u32 n_hi = 1U << HI_BITS;
    const u32 n_lo = 1U << LO_BITS;

    // Separate indices with req_mod == -1 (must == 0) vs mod mask > 0
    std::vector<int> zero_cols;
    std::vector<std::pair<int, int16_t>> mod_cols;
    for (int c = 0; c < n_cols; ++c) {
        if (req_mod[c] < 0) zero_cols.push_back(c);
        else if (req_mod[c] > 0) mod_cols.emplace_back(c, req_mod[c]);
    }
    // Check first-failing columns first! Put highest modulus (63, then 31, then 15) first for instant early exit!
    std::sort(mod_cols.begin(), mod_cols.end(), [](auto a, auto b) { return a.second > b.second; });

    long long total_surv = 0;
    long long w0_counts[9] = {0}; // |W(0)| / 32 in 0..8 (0, 32, 64, 96, 128, 160, 192, 224, 256)
    std::vector<u32> sample_masks;

    #pragma omp parallel reduction(+:total_surv)
    {
        long long loc_w0[9] = {0};
        std::vector<u32> loc_samples;
        int16_t W[64];

        #pragma omp for schedule(dynamic, 1)
        for (u32 hi = 0; hi < n_hi; ++hi) {
            // Initialize state for free_bits = (hi << LO_BITS)
            u32 f_state = hi << LO_BITS;
            u32 orb_bits = 0;
            for (int k = 0; k < n_free; ++k) {
                if ((f_state >> k) & 1U) orb_bits |= (1U << free_idx[k]);
            }
            for (int p = 0; p < n_piv; ++p) {
                if (__builtin_popcount(f_state & piv_mask[p]) & 1) orb_bits |= (1U << piv_idx[p]);
            }
            memcpy(W, W0_base.data(), sizeof(int16_t) * n_pad);
            for (int j = 0; j < n_orbs; ++j) {
                if ((orb_bits >> j) & 1U) {
                    const int16_t* d = &S2[j * n_pad];
                    for (int c = 0; c < n_pad; ++c) W[c] -= d[c];
                }
            }

            auto check_and_record = [&]() {
                // Fast check: W[0] must be div by 64, then mod_cols, then zero_cols
                for (const auto& mc : mod_cols) {
                    if (W[mc.first] & mc.second) return;
                }
                for (int zc : zero_cols) {
                    if (W[zc] != 0) return;
                }
                total_surv++;
                int a0 = W[0] < 0 ? -W[0] : W[0];
                int bin = a0 >> 5;
                if (bin >= 0 && bin <= 8) loc_w0[bin]++;
                if (loc_samples.size() < 8) loc_samples.push_back(orb_bits);
            };

            check_and_record();
            for (u32 step = 1; step < n_lo; ++step) {
                int k = __builtin_ctz(step);
                // Flip free_idx[k]
                int oi = free_idx[k];
                const int16_t* d0 = &S2[oi * n_pad];
                if ((orb_bits >> oi) & 1U) {
                    for (int c = 0; c < n_pad; ++c) W[c] += d0[c];
                } else {
                    for (int c = 0; c < n_pad; ++c) W[c] -= d0[c];
                }
                orb_bits ^= (1U << oi);

                // Flip dependent pivot orbits
                for (int p = 0; p < n_piv; ++p) {
                    if ((piv_mask[p] >> k) & 1U) {
                        int pi = piv_idx[p];
                        const int16_t* dp = &S2[pi * n_pad];
                        if ((orb_bits >> pi) & 1U) {
                            for (int c = 0; c < n_pad; ++c) W[c] += dp[c];
                        } else {
                            for (int c = 0; c < n_pad; ++c) W[c] -= dp[c];
                        }
                        orb_bits ^= (1U << pi);
                    }
                }
                check_and_record();
            }
        }

        #pragma omp critical
        {
            for (int i = 0; i < 9; ++i) w0_counts[i] += loc_w0[i];
            for (u32 s : loc_samples) if (sample_masks.size() < 32) sample_masks.push_back(s);
        }
    }

    double dt = std::chrono::duration<double>(std::chrono::steady_clock::now() - t0).count();
    printf("{\"n_free\":%d,\"n_cols\":%d,\"total_checked\":%llu,\"total_surv\":%lld,\"time_s\":%.3f,\"w0_by_32\":[",
           n_free, n_cols, (unsigned long long)(1ULL << n_free), total_surv, dt);
    for (int i = 0; i < 9; ++i) printf("%s%lld", i ? "," : "", w0_counts[i]);
    printf("],\"sample_masks\":[");
    for (size_t i = 0; i < sample_masks.size(); ++i) printf("%s%u", i ? "," : "", sample_masks[i]);
    printf("]}\n");
    return 0;
}
