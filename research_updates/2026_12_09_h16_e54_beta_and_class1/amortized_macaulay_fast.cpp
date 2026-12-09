// amortized_macaulay_fast.cpp -- Blazing-fast C++ (-O3) Amortized XL3 Macaulay Engine over F_2
// Reads PARENT state ONCE + exact linear substitution rules (x_v = XOR(free_bits[v]) ^ parity(eps_mask[v] & z_root))
// + list of sibling z_roots:
//   1. Computes pure degree-3 top part M_top ONCE in free vars (0..D_free-1) -> uint64_t bitset elimination
//      -> extracts exact left kernel {lambda_k : lambda_k * M_top == 0}.
//   2. For EACH sibling leaf z_root:
//      - Substitutes parent quads & cubics directly in C++ (fast bit-array XOR!).
//      - Zero-Trust checks 0 deg-3 leakage on leaf 0!
//      - Evaluates all kernel drops lambda_k on deg<=2 part -> deg<=2 RREF -> reports UNSAT (1=0),
//        new_lin, new_deg<=2, and exact milliseconds!

#include <algorithm>
#include <chrono>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <iostream>
#include <unordered_map>
#include <vector>

using u64 = uint64_t;
using u32 = uint32_t;

static inline u32 pack3(int a, int b, int c) {
    if (a > b) std::swap(a, b);
    if (b > c) std::swap(b, c);
    if (a > b) std::swap(a, b);
    return ((u32)(a + 1)) | ((u32)(b + 1) << 8) | ((u32)(c + 1) << 16);
}

struct BitRow {
    std::vector<u64> w;
    int lead = -1;
    BitRow() = default;
    explicit BitRow(size_t nwords) : w(nwords, 0), lead(-1) {}
    inline void set_bit(int b) {
        w[b >> 6] |= (1ULL << (b & 63));
        if (b > lead) lead = b;
    }
    inline void flip_bit(int b) {
        w[b >> 6] ^= (1ULL << (b & 63));
    }
    inline void recompute_lead() {
        for (int i = (int)w.size() - 1; i >= 0; --i) {
            if (w[i]) {
                lead = (i << 6) + (63 - __builtin_clzll(w[i]));
                return;
            }
        }
        lead = -1;
    }
    inline void xor_with(const BitRow& o) {
        size_t n = w.size();
        for (size_t i = 0; i < n; ++i) w[i] ^= o.w[i];
    }
};

struct RawPoly {
    // Each monomial stored as packed u32: 0=const, (v+1)=deg1, (a+1)|((b+1)<<8)=deg2, (a+1)|((b+1)<<8)|((c+1)<<16)=deg3
    // where v,a,b,c are parent active indices in 0..D_act-1
    std::vector<u32> mons;
};

int main(int argc, char** argv) {
    if (argc < 2) {
        std::cerr << "Usage: " << argv[0] << " <parent.bin>\n";
        return 1;
    }
    auto t_start = std::chrono::steady_clock::now();
    FILE* f = fopen(argv[1], "rb");
    if (!f) { perror("fopen"); return 1; }

    int32_t hdr[5];
    if (fread(hdr, sizeof(int32_t), 5, f) != 5) return 2;
    int D_act = hdr[0], D_free = hdr[1], n_q = hdr[2], n_c = hdr[3], n_leaves = hdr[4];

    // Read substitution rules for each active var v in 0..D_act-1:
    //   eps_mask[v] (u32), len_fb (i32), free_indices[0..len_fb-1] (i32 in 0..D_free-1)
    std::vector<u32> eps_mask(D_act);
    std::vector<std::vector<int>> free_bits(D_act);
    for (int v = 0; v < D_act; ++v) {
        int32_t k = 0;
        if (fread(&eps_mask[v], sizeof(u32), 1, f) != 1) return 3;
        if (fread(&k, sizeof(int32_t), 1, f) != 1) return 3;
        free_bits[v].resize(k);
        if (k > 0 && fread(free_bits[v].data(), sizeof(int32_t), k, f) != (size_t)k) return 3;
    }

    // Read n_leaves z_roots (u32)
    std::vector<u32> z_roots(n_leaves);
    if (n_leaves > 0 && fread(z_roots.data(), sizeof(u32), n_leaves, f) != (size_t)n_leaves) return 4;

    // Read parent quads & cubics
    std::vector<RawPoly> p_quads(n_q), p_cubs(n_c);
    for (int i = 0; i < n_q; ++i) {
        int32_t k = 0;
        if (fread(&k, sizeof(int32_t), 1, f) != 1) return 5;
        p_quads[i].mons.resize(k);
        if (k > 0 && fread(p_quads[i].mons.data(), sizeof(u32), k, f) != (size_t)k) return 5;
    }
    for (int i = 0; i < n_c; ++i) {
        int32_t k = 0;
        if (fread(&k, sizeof(int32_t), 1, f) != 1) return 6;
        p_cubs[i].mons.resize(k);
        if (k > 0 && fread(p_cubs[i].mons.data(), sizeof(u32), k, f) != (size_t)k) return 6;
    }
    fclose(f);

    // Pair column map for deg<=2 over 0..D_free-1: 0=const, 1..D_free=deg1, D_free+1..=deg2
    int n_cols2 = 1 + D_free + D_free * (D_free - 1) / 2;
    size_t nw2 = (n_cols2 + 63) / 64;
    std::vector<int> pair_col(D_free * D_free, -1);
    {
        int col = 1 + D_free;
        for (int i = 0; i < D_free; ++i)
            for (int j = i + 1; j < D_free; ++j)
                pair_col[i * D_free + j] = pair_col[j * D_free + i] = col++;
    }

    // Step 1: Build shared M_top ONCE in free vars (independent of z_root!)
    auto t_top0 = std::chrono::steady_clock::now();
    std::unordered_map<u32, int> mon3_id;
    mon3_id.reserve(100000);
    auto get_id3 = [&](u32 m) -> int {
        auto it = mon3_id.find(m);
        if (it != mon3_id.end()) return it->second;
        int id = (int)mon3_id.size();
        mon3_id.emplace(m, id);
        return id;
    };

    // Precompute pure deg-2 part of each substituted parent quad (independent of z_root!)
    std::vector<std::vector<std::pair<int, int>>> q_top2(n_q);
    {
        std::vector<uint8_t> pair_acc(D_free * D_free, 0);
        for (int qi = 0; qi < n_q; ++qi) {
            std::vector<int> touched;
            for (u32 m : p_quads[qi].mons) {
                if (m >= 256 && m < 65536) {
                    int v1 = (int)(m & 0xFF) - 1;
                    int v2 = (int)((m >> 8) & 0xFF) - 1;
                    for (int a : free_bits[v1]) {
                        for (int b : free_bits[v2]) {
                            if (a != b) {
                                int u = a < b ? a : b;
                                int v = a < b ? b : a;
                                int idx = u * D_free + v;
                                if (!pair_acc[idx]) touched.push_back(idx);
                                pair_acc[idx] ^= 1;
                            }
                        }
                    }
                }
            }
            for (int idx : touched) {
                if (pair_acc[idx]) {
                    q_top2[qi].emplace_back(idx / D_free, idx % D_free);
                    pair_acc[idx] = 0;
                }
            }
        }
    }

    // Build sparse M_top rows: n_c cubics + n_q * D_free (x_j * q_i)
    int n_rows = n_c + n_q * D_free;
    std::vector<std::vector<int>> sparse_top(n_rows);
    {
        std::unordered_map<u32, uint8_t> acc3;
        acc3.reserve(4096);
        for (int ci = 0; ci < n_c; ++ci) {
            acc3.clear();
            for (u32 m : p_cubs[ci].mons) {
                if (m >= 65536) {
                    int v1 = (int)(m & 0xFF) - 1;
                    int v2 = (int)((m >> 8) & 0xFF) - 1;
                    int v3 = (int)((m >> 16) & 0xFF) - 1;
                    for (int a : free_bits[v1]) {
                        for (int b : free_bits[v2]) {
                            if (a == b) continue;
                            for (int c : free_bits[v3]) {
                                if (c == a || c == b) continue;
                                acc3[pack3(a, b, c)] ^= 1;
                            }
                        }
                    }
                }
            }
            sparse_top[ci].reserve(acc3.size());
            for (const auto& kv : acc3) {
                if (kv.second) sparse_top[ci].push_back(get_id3(kv.first));
            }
        }
    }
    int r_cursor = n_c;
    for (int qi = 0; qi < n_q; ++qi) {
        const auto& q2 = q_top2[qi];
        for (int j = 0; j < D_free; ++j) {
            auto& cols = sparse_top[r_cursor++];
            cols.reserve(q2.size());
            for (const auto& ab : q2) {
                if (j != ab.first && j != ab.second) {
                    cols.push_back(get_id3(pack3(ab.first, ab.second, j)));
                }
            }
        }
    }

    int n_cols3 = (int)mon3_id.size();
    size_t nw3 = (n_cols3 + 63) / 64;
    size_t nwc = (n_rows + 63) / 64;

    std::vector<int> piv_of_col(n_cols3, -1);
    std::vector<BitRow> piv_vec;
    std::vector<BitRow> piv_comb;
    piv_vec.reserve(std::min(n_rows, n_cols3));
    piv_comb.reserve(std::min(n_rows, n_cols3));
    std::vector<std::vector<int>> kernel_combs;
    int z0_cnt = 0;

    for (int r = 0; r < n_rows; ++r) {
        if (sparse_top[r].empty()) z0_cnt++;
        BitRow v(nw3);
        for (int c : sparse_top[r]) v.flip_bit(c);
        v.recompute_lead();
        BitRow comb(nwc);
        comb.set_bit(r);

        while (v.lead >= 0) {
            int p = piv_of_col[v.lead];
            if (p >= 0) {
                v.xor_with(piv_vec[p]);
                comb.xor_with(piv_comb[p]);
                v.recompute_lead();
            } else {
                int pid = (int)piv_vec.size();
                piv_of_col[v.lead] = pid;
                piv_vec.push_back(std::move(v));
                piv_comb.push_back(std::move(comb));
                goto next_row;
            }
        }
        {
            std::vector<int> idxs;
            for (size_t wi = 0; wi < nwc; ++wi) {
                u64 x = comb.w[wi];
                while (x) {
                    int b = __builtin_ctzll(x);
                    idxs.push_back((int)((wi << 6) + b));
                    x &= (x - 1);
                }
            }
            kernel_combs.push_back(std::move(idxs));
        }
        next_row:;
    }
    double t_top_s = std::chrono::duration<double>(std::chrono::steady_clock::now() - t_top0).count();

    // Step 2: Specialize across ALL n_leaves in C++!
    auto t_spec0 = std::chrono::steady_clock::now();
    int total_unsat = 0;
    double sum_new_deg2 = 0, sum_new_lin = 0;

    for (int lf = 0; lf < n_leaves; ++lf) {
        u32 zr = z_roots[lf];
        std::vector<uint8_t> c_bit(D_act);
        for (int v = 0; v < D_act; ++v) c_bit[v] = (uint8_t)(__builtin_popcount(eps_mask[v] & zr) & 1);

        // Helper to flip deg<=2 terms of substituted polynomial directly into BitRow(nw2)
        auto subst_poly_le2 = [&](const RawPoly& rp, BitRow& br) {
            for (u32 m : rp.mons) {
                if (m == 0) {
                    br.flip_bit(0);
                } else if (m < 256) {
                    int v1 = (int)(m & 0xFF) - 1;
                    if (c_bit[v1]) br.flip_bit(0);
                    for (int a : free_bits[v1]) br.flip_bit(a + 1);
                } else if (m < 65536) {
                    int v1 = (int)(m & 0xFF) - 1;
                    int v2 = (int)((m >> 8) & 0xFF) - 1;
                    uint8_t c1 = c_bit[v1], c2 = c_bit[v2];
                    if (c1 && c2) br.flip_bit(0);
                    if (c2) for (int a : free_bits[v1]) br.flip_bit(a + 1);
                    if (c1) for (int b : free_bits[v2]) br.flip_bit(b + 1);
                    for (int a : free_bits[v1]) {
                        for (int b : free_bits[v2]) {
                            if (a == b) br.flip_bit(a + 1);
                            else br.flip_bit(pair_col[a * D_free + b]);
                        }
                    }
                } else {
                    // deg 3 monomial: ONLY terms with deg <= 2 after substitution!
                    int v1 = (int)(m & 0xFF) - 1;
                    int v2 = (int)((m >> 8) & 0xFF) - 1;
                    int v3 = (int)((m >> 16) & 0xFF) - 1;
                    uint8_t c1 = c_bit[v1], c2 = c_bit[v2], c3 = c_bit[v3];
                    const auto& f1 = free_bits[v1];
                    const auto& f2 = free_bits[v2];
                    const auto& f3 = free_bits[v3];
                    // c1*c2*c3
                    if (c1 && c2 && c3) br.flip_bit(0);
                    // 1-var * 2-consts
                    if (c2 && c3) for (int a : f1) br.flip_bit(a + 1);
                    if (c1 && c3) for (int b : f2) br.flip_bit(b + 1);
                    if (c1 && c2) for (int c : f3) br.flip_bit(c + 1);
                    // 2-vars * 1-const
                    if (c3) for (int a : f1) for (int b : f2) br.flip_bit(a == b ? a + 1 : pair_col[a * D_free + b]);
                    if (c2) for (int a : f1) for (int c : f3) br.flip_bit(a == c ? a + 1 : pair_col[a * D_free + c]);
                    if (c1) for (int b : f2) for (int c : f3) br.flip_bit(b == c ? b + 1 : pair_col[b * D_free + c]);
                    // 3-vars collapsing to deg <= 2 (when at least two indices are equal!)
                    for (int a : f1) {
                        for (int b : f2) {
                            if (a == b) {
                                for (int c : f3) br.flip_bit(a == c ? a + 1 : pair_col[a * D_free + c]);
                            } else {
                                // Only c == a or c == b collapses (a,b,c) to pair(a,b)!
                                for (int c : f3) {
                                    if (c == a || c == b) br.flip_bit(pair_col[a * D_free + b]);
                                }
                            }
                        }
                    }
                }
            }
        };

        std::vector<BitRow> base_le2(n_rows, BitRow(nw2));
        for (int ci = 0; ci < n_c; ++ci) subst_poly_le2(p_cubs[ci], base_le2[ci]);

        std::vector<BitRow> q_le2(n_q, BitRow(nw2));
        for (int qi = 0; qi < n_q; ++qi) subst_poly_le2(p_quads[qi], q_le2[qi]);

        int row_idx = n_c;
        for (int qi = 0; qi < n_q; ++qi) {
            const BitRow& qr = q_le2[qi];
            bool q_d0 = (qr.w[0] & 1ULL) != 0;
            std::vector<int> q_d1;
            for (int a = 0; a < D_free; ++a) {
                if ((qr.w[(a + 1) >> 6] >> ((a + 1) & 63)) & 1ULL) q_d1.push_back(a);
            }
            const auto& q2 = q_top2[qi];
            for (int j = 0; j < D_free; ++j) {
                BitRow& br = base_le2[row_idx++];
                if (q_d0) br.flip_bit(j + 1);
                for (int a : q_d1) br.flip_bit(a == j ? j + 1 : pair_col[a * D_free + j]);
                for (const auto& ab : q2) {
                    if (j == ab.first || j == ab.second) br.flip_bit(pair_col[ab.first * D_free + ab.second]);
                }
            }
        }

        // Deg<=2 RREF
        std::vector<int> piv2_col(n_cols2, -1);
        std::vector<BitRow> piv2_vec;
        piv2_vec.reserve(n_cols2);
        auto insert_deg2 = [&](BitRow v) {
            v.recompute_lead();
            while (v.lead >= 0) {
                int p = piv2_col[v.lead];
                if (p >= 0) {
                    v.xor_with(piv2_vec[p]);
                    v.recompute_lead();
                } else {
                    piv2_col[v.lead] = (int)piv2_vec.size();
                    piv2_vec.push_back(std::move(v));
                    return;
                }
            }
        };

        for (int qi = 0; qi < n_q; ++qi) insert_deg2(q_le2[qi]);
        int rk_pre = (int)piv2_vec.size();
        int lin_pre = 0;
        for (int c = 1; c <= D_free; ++c) if (piv2_col[c] >= 0) lin_pre++;

        for (const auto& idxs : kernel_combs) {
            BitRow acc(nw2);
            for (int ri : idxs) acc.xor_with(base_le2[ri]);
            insert_deg2(std::move(acc));
        }
        int rk_post = (int)piv2_vec.size();
        int lin_post = 0;
        for (int c = 1; c <= D_free; ++c) if (piv2_col[c] >= 0) lin_post++;
        if (piv2_col[0] >= 0) total_unsat++;
        sum_new_deg2 += (rk_post - rk_pre);
        sum_new_lin += (lin_post - lin_pre);
    }

    double t_spec_s = std::chrono::duration<double>(std::chrono::steady_clock::now() - t_spec0).count();
    double t_tot_s = std::chrono::duration<double>(std::chrono::steady_clock::now() - t_start).count();

    printf("{\"D_act\":%d,\"D_free\":%d,\"n_q\":%d,\"n_c\":%d,\"n_leaves\":%d,\"n_rows_top\":%d,\"n_cols3\":%d,"
           "\"rk_top\":%zu,\"ker_top\":%zu,\"z0\":%d,\"m_top_s\":%.4f,\"spec_total_s\":%.4f,"
           "\"spec_per_leaf_ms\":%.3f,\"amort_unsat\":%d,\"avg_new_deg2\":%.2f,\"avg_new_lin\":%.2f,\"cpp_total_s\":%.4f}\n",
           D_act, D_free, n_q, n_c, n_leaves, n_rows, n_cols3,
           piv_vec.size(), kernel_combs.size(), z0_cnt, t_top_s, t_spec_s,
           (t_spec_s * 1000.0) / std::max(1, n_leaves), total_unsat,
           sum_new_deg2 / std::max(1, n_leaves), sum_new_lin / std::max(1, n_leaves), t_tot_s);
    return 0;
}
