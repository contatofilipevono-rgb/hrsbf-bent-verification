// amortized_macaulay_fast.cpp -- Blazing-fast C++ (-O3) Amortized XL3 Macaulay Engine over F_2
// Input (binary/text file):
//   D_free, n_q, n_c, n_leaves
//   For each leaf r = 0..n_leaves-1:
//     n_q quadratic polynomials (each: k, followed by k monomials encoded as (v0,v1) or 0)
//     n_c cubic polynomials (each: k, followed by k monomials encoded as (v0,v1,v2))
// All leaves MUST share the same degree-3 top part M_top (verified Zero-Trust on leaf 0 vs leaf 1!).
// 1. Eliminates M_top ONCE (cubics + x_j * quads) using uint64_t bitsets -> extracts left kernel {lambda_k}.
// 2. For EACH leaf r = 0..n_leaves-1:
//    Evaluates every kernel drop lambda_k on the deg<=2 part, runs deg<=2 RREF -> reports UNSAT (1=0),
//    new_lin, new_deg<=2, and total wall-clock milliseconds!

#include <algorithm>
#include <chrono>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <fstream>
#include <iostream>
#include <unordered_map>
#include <vector>

using u64 = uint64_t;
using u32 = uint32_t;

struct MonKey {
    // Pack up to 3 sorted vars (0..127) into u32: 0 = const, (v+1) = deg1, etc.
    static inline u32 pack0() { return 0; }
    static inline u32 pack1(int a) { return (u32)(a + 1); }
    static inline u32 pack2(int a, int b) {
        if (a > b) std::swap(a, b);
        return ((u32)(a + 1)) | ((u32)(b + 1) << 8);
    }
    static inline u32 pack3(int a, int b, int c) {
        if (a > b) std::swap(a, b);
        if (b > c) std::swap(b, c);
        if (a > b) std::swap(a, b);
        return ((u32)(a + 1)) | ((u32)(b + 1) << 8) | ((u32)(c + 1) << 16);
    }
    static inline int deg(u32 m) {
        if (m == 0) return 0;
        if (m < 256) return 1;
        if (m < 65536) return 2;
        return 3;
    }
};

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
    inline bool test_bit(int b) const {
        return (w[b >> 6] >> (b & 63)) & 1ULL;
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

struct Poly {
    std::vector<u32> d3;
    std::vector<u32> d2;
    std::vector<u32> d1;
    bool d0 = false;
};

int main(int argc, char** argv) {
    if (argc < 2) {
        std::cerr << "Usage: " << argv[0] << " <input.bin>\n";
        return 1;
    }
    auto t_start = std::chrono::steady_clock::now();
    FILE* f = fopen(argv[1], "rb");
    if (!f) { perror("fopen"); return 1; }

    int32_t hdr[4];
    if (fread(hdr, sizeof(int32_t), 4, f) != 4) return 2;
    int D = hdr[0], n_q = hdr[1], n_c = hdr[2], n_leaves = hdr[3];

    // Map deg<=2 monomials to col indices: 0 = const 1, 1..D = deg1, D+1.. = deg2
    int n_cols2 = 1 + D + D * (D - 1) / 2;
    std::vector<int> pair_col(D * D, -1);
    {
        int col = 1 + D;
        for (int i = 0; i < D; ++i)
            for (int j = i + 1; j < D; ++j)
                pair_col[i * D + j] = pair_col[j * D + i] = col++;
    }
    auto mon2_to_col = [&](u32 m) -> int {
        int dg = MonKey::deg(m);
        if (dg == 0) return 0;
        if (dg == 1) return (int)(m & 0xFF);
        int a = (int)(m & 0xFF) - 1;
        int b = (int)((m >> 8) & 0xFF) - 1;
        return pair_col[a * D + b];
    };

    // Read all leaves
    std::vector<std::vector<Poly>> leaves_q(n_leaves, std::vector<Poly>(n_q));
    std::vector<std::vector<Poly>> leaves_c(n_leaves, std::vector<Poly>(n_c));
    for (int r = 0; r < n_leaves; ++r) {
        for (int i = 0; i < n_q; ++i) {
            int32_t k = 0;
            if (fread(&k, sizeof(int32_t), 1, f) != 1) return 3;
            std::vector<u32> ms(k);
            if (k > 0 && fread(ms.data(), sizeof(u32), k, f) != (size_t)k) return 3;
            for (u32 m : ms) {
                int dg = MonKey::deg(m);
                if (dg == 0) leaves_q[r][i].d0 ^= true;
                else if (dg == 1) leaves_q[r][i].d1.push_back(m);
                else if (dg == 2) leaves_q[r][i].d2.push_back(m);
                else leaves_q[r][i].d3.push_back(m);
            }
        }
        for (int i = 0; i < n_c; ++i) {
            int32_t k = 0;
            if (fread(&k, sizeof(int32_t), 1, f) != 1) return 4;
            std::vector<u32> ms(k);
            if (k > 0 && fread(ms.data(), sizeof(u32), k, f) != (size_t)k) return 4;
            for (u32 m : ms) {
                int dg = MonKey::deg(m);
                if (dg == 0) leaves_c[r][i].d0 ^= true;
                else if (dg == 1) leaves_c[r][i].d1.push_back(m);
                else if (dg == 2) leaves_c[r][i].d2.push_back(m);
                else leaves_c[r][i].d3.push_back(m);
            }
        }
    }
    fclose(f);

    // ZT check: leaf 0 and leaf 1 MUST have identical deg-3 parts (cubics) and deg-2 parts (quads)
    if (n_leaves >= 2) {
        for (int i = 0; i < n_c; ++i) {
            auto a = leaves_c[0][i].d3, b = leaves_c[1][i].d3;
            std::sort(a.begin(), a.end()); std::sort(b.begin(), b.end());
            if (a != b) { std::cerr << "ZT FAIL: cubic deg-3 differs between leaf 0 and leaf 1!\n"; return 5; }
        }
        for (int i = 0; i < n_q; ++i) {
            auto a = leaves_q[0][i].d2, b = leaves_q[1][i].d2;
            std::sort(a.begin(), a.end()); std::sort(b.begin(), b.end());
            if (a != b) { std::cerr << "ZT FAIL: quad deg-2 differs between leaf 0 and leaf 1!\n"; return 5; }
        }
    }

    // Step 1: Build shared M_top ONCE from leaf 0!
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

    struct RowMeta { int kind; int idx; int j; }; // kind 0 = cubic, 1 = x_j * q_i
    std::vector<RowMeta> row_meta;
    std::vector<std::vector<int>> sparse_top;
    row_meta.reserve(n_c + n_q * D);
    sparse_top.reserve(n_c + n_q * D);

    for (int ci = 0; ci < n_c; ++ci) {
        std::vector<int> cols;
        cols.reserve(leaves_c[0][ci].d3.size());
        for (u32 m : leaves_c[0][ci].d3) cols.push_back(get_id3(m));
        sparse_top.push_back(std::move(cols));
        row_meta.push_back({0, ci, -1});
    }
    for (int qi = 0; qi < n_q; ++qi) {
        const auto& q2 = leaves_q[0][qi].d2;
        for (int j = 0; j < D; ++j) {
            std::vector<int> cols;
            cols.reserve(q2.size());
            for (u32 m : q2) {
                int a = (int)(m & 0xFF) - 1;
                int b = (int)((m >> 8) & 0xFF) - 1;
                if (j != a && j != b) {
                    cols.push_back(get_id3(MonKey::pack3(a, b, j)));
                }
            }
            sparse_top.push_back(std::move(cols));
            row_meta.push_back({1, qi, j});
        }
    }

    int n_rows = (int)row_meta.size();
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
        // v == 0 -> kernel vector!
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
    size_t nw2 = (n_cols2 + 63) / 64;
    int total_unsat = 0;
    double sum_new_deg2 = 0, sum_new_lin = 0;

    for (int lf = 0; lf < n_leaves; ++lf) {
        // Prebuild deg<=2 BitRow for every base row (cubics + x_j * quads)
        std::vector<BitRow> base_le2(n_rows, BitRow(nw2));
        for (int ci = 0; ci < n_c; ++ci) {
            const auto& cp = leaves_c[lf][ci];
            if (cp.d0) base_le2[ci].flip_bit(0);
            for (u32 m : cp.d1) base_le2[ci].flip_bit(mon2_to_col(m));
            for (u32 m : cp.d2) base_le2[ci].flip_bit(mon2_to_col(m));
        }
        int row_idx = n_c;
        for (int qi = 0; qi < n_q; ++qi) {
            const auto& qp = leaves_q[lf][qi];
            for (int j = 0; j < D; ++j) {
                BitRow& br = base_le2[row_idx++];
                // x_j * (d0 + d1 + d2):
                // d0 * x_j -> x_j (col j+1)
                if (qp.d0) br.flip_bit(j + 1);
                // d1 * x_j -> x_a * x_j (if a == j: x_j; else pair(a,j))
                for (u32 m : qp.d1) {
                    int a = (int)(m & 0xFF) - 1;
                    if (a == j) br.flip_bit(j + 1);
                    else br.flip_bit(pair_col[a * D + j]);
                }
                // d2 * x_j -> if j in {a,b}, collapses to pair(a,b)! (x_j^2 = x_j)
                for (u32 m : qp.d2) {
                    int a = (int)(m & 0xFF) - 1;
                    int b = (int)((m >> 8) & 0xFF) - 1;
                    if (j == a || j == b) br.flip_bit(pair_col[a * D + b]);
                }
            }
        }

        // Insert base quads (q_i * 1) into deg<=2 basis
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

        for (int qi = 0; qi < n_q; ++qi) {
            BitRow v(nw2);
            const auto& qp = leaves_q[lf][qi];
            if (qp.d0) v.flip_bit(0);
            for (u32 m : qp.d1) v.flip_bit(mon2_to_col(m));
            for (u32 m : qp.d2) v.flip_bit(mon2_to_col(m));
            insert_deg2(std::move(v));
        }
        int rk_pre = (int)piv2_vec.size();
        int lin_pre = 0;
        for (int c = 1; c <= D; ++c) if (piv2_col[c] >= 0) lin_pre++;

        // Apply ALL amortized kernel combinations!
        for (const auto& idxs : kernel_combs) {
            BitRow acc(nw2);
            for (int ri : idxs) acc.xor_with(base_le2[ri]);
            insert_deg2(std::move(acc));
        }
        int rk_post = (int)piv2_vec.size();
        int lin_post = 0;
        for (int c = 1; c <= D; ++c) if (piv2_col[c] >= 0) lin_post++;
        bool unsat = (piv2_col[0] >= 0);
        if (unsat) total_unsat++;
        sum_new_deg2 += (rk_post - rk_pre);
        sum_new_lin += (lin_post - lin_pre);
    }
    double t_spec_s = std::chrono::duration<double>(std::chrono::steady_clock::now() - t_spec0).count();
    double t_tot_s = std::chrono::duration<double>(std::chrono::steady_clock::now() - t_start).count();

    printf("{\"D_free\":%d,\"n_q\":%d,\"n_c\":%d,\"n_leaves\":%d,\"n_rows_top\":%d,\"n_cols3\":%d,"
           "\"rk_top\":%zu,\"ker_top\":%zu,\"z0\":%d,\"m_top_s\":%.4f,\"spec_total_s\":%.4f,"
           "\"spec_per_leaf_ms\":%.3f,\"amort_unsat\":%d,\"avg_new_deg2\":%.2f,\"avg_new_lin\":%.2f,\"cpp_total_s\":%.4f}\n",
           D, n_q, n_c, n_leaves, n_rows, n_cols3,
           piv_vec.size(), kernel_combs.size(), z0_cnt, t_top_s, t_spec_s,
           (t_spec_s * 1000.0) / std::max(1, n_leaves), total_unsat,
           sum_new_deg2 / std::max(1, n_leaves), sum_new_lin / std::max(1, n_leaves), t_tot_s);
    return 0;
}
