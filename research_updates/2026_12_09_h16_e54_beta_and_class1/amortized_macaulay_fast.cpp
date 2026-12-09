// amortized_macaulay_fast.cpp (Gen 56) -- OpenMP + Iterated Linear-Substitution & Quad-XL3 Closure!
// Reads PARENT state ONCE + substitution rules + sibling z_roots:
//   1. Eliminates shared M_top ONCE (cubics + x_j * quads) -> left kernel {lambda_k}.
//   2. In parallel across all sibling leaves (#pragma omp parallel for):
//      - Substitutes parent quads & cubics directly in C++.
//      - Applies ALL kernel drops lambda_k -> deg<=2 RREF.
//      - Iterated linear-substitution cascade: whenever linear eqs drop, substitutes them into all
//        quadratics and re-RREFs until fixed point or 1=0 (UNSAT)!
//      - If still open and q_rem >= 3 * D_rem (super-overdetermined, e.g. 1100 quads in 59 vars!),
//        runs a fast deg-3 quad-only XL3 pass (x_j * q_i on up to 80 quadratics) to hit 1=0!
//   3. Prints JSON with exact UNSAT counts (by round1 / lin_cascade / quad_xl3), survivor (D,q), and timing!

#include <algorithm>
#include <chrono>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <iostream>
#include <string>
#include <unordered_map>
#include <vector>
#ifdef _OPENMP
#include <omp.h>
#endif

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

struct RawPoly {
    std::vector<u32> mons;
};

struct Deg2Sys {
    int D;
    int n_cols2;
    size_t nw2;
    std::vector<int> pair_col;
    std::vector<std::pair<int, int>> col_to_pair;
    std::vector<int> piv_col;
    std::vector<BitRow> piv_vec;

    explicit Deg2Sys(int d) : D(d) {
        n_cols2 = 1 + D + D * (D - 1) / 2;
        nw2 = (n_cols2 + 63) / 64;
        pair_col.assign(D * D, -1);
        col_to_pair.resize(n_cols2, {-1, -1});
        int col = 1 + D;
        for (int i = 0; i < D; ++i) {
            for (int j = i + 1; j < D; ++j) {
                pair_col[i * D + j] = pair_col[j * D + i] = col;
                col_to_pair[col] = {i, j};
                col++;
            }
        }
        piv_col.assign(n_cols2, -1);
        piv_vec.reserve(n_cols2);
    }

    inline void insert(BitRow v) {
        v.recompute_lead();
        while (v.lead >= 0) {
            int p = piv_col[v.lead];
            if (p >= 0) {
                v.xor_with(piv_vec[p]);
                v.recompute_lead();
            } else {
                piv_col[v.lead] = (int)piv_vec.size();
                piv_vec.push_back(std::move(v));
                return;
            }
        }
    }

    inline bool is_unsat() const { return piv_col[0] >= 0; }

    inline int count_lin() const {
        int cnt = 0;
        for (int c = 1; c <= D; ++c) if (piv_col[c] >= 0) cnt++;
        return cnt;
    }

    inline int count_quad() const {
        int cnt = 0;
        for (int c = 1 + D; c < n_cols2; ++c) if (piv_col[c] >= 0) cnt++;
        return cnt;
    }

    // Substitute all discovered linear pivots (cols 1..D) into all quadratic rows, returning a new Deg2Sys!
    Deg2Sys substitute_linears() const {
        // Back-substitute linear rows so each pivot var is expressed ONLY in terms of non-pivot vars + const 1
        std::vector<int> lin_piv_vars;
        std::vector<BitRow> lin_rows;
        for (int c = 1; c <= D; ++c) {
            if (piv_col[c] >= 0) {
                lin_piv_vars.push_back(c - 1);
                lin_rows.push_back(piv_vec[piv_col[c]]);
            }
        }
        // Back-eliminate higher pivot vars from earlier linear rows (piv_vec[piv_col[c]] has lead == c, so
        // lower bits < c may still contain other pivot vars! Eliminate top-down: c from 1..D!)
        for (size_t i = 0; i < lin_rows.size(); ++i) {
            for (int j = (int)i - 1; j >= 0; --j) {
                int pj = lin_piv_vars[j] + 1;
                if (lin_rows[i].test_bit(pj)) {
                    lin_rows[i].xor_with(lin_rows[j]);
                }
            }
        }
        std::vector<int> is_piv(D, -1);
        for (size_t i = 0; i < lin_piv_vars.size(); ++i) is_piv[lin_piv_vars[i]] = (int)i;
        std::vector<int> new_id(D, -1);
        int D_new = 0;
        for (int v = 0; v < D; ++v) if (is_piv[v] < 0) new_id[v] = D_new++;

        // For each old var v in 0..D-1: expr[v] = (const_bit, list of new_var indices)
        std::vector<uint8_t> v_const(D, 0);
        std::vector<std::vector<int>> v_vars(D);
        for (int v = 0; v < D; ++v) {
            if (is_piv[v] < 0) {
                v_vars[v].push_back(new_id[v]);
            } else {
                const BitRow& lr = lin_rows[is_piv[v]];
                v_const[v] = lr.test_bit(0) ? 1 : 0;
                for (int u = 0; u < D; ++u) {
                    if (is_piv[u] < 0 && lr.test_bit(u + 1)) {
                        v_vars[v].push_back(new_id[u]);
                    }
                }
            }
        }

        Deg2Sys nxt(D_new);
        for (int c = 1 + D; c < n_cols2; ++c) {
            if (piv_col[c] < 0) continue;
            const BitRow& qr = piv_vec[piv_col[c]];
            BitRow nr(nxt.nw2);
            if (qr.test_bit(0)) nr.flip_bit(0);
            for (int v = 0; v < D; ++v) {
                if (!qr.test_bit(v + 1)) continue;
                if (v_const[v]) nr.flip_bit(0);
                for (int nv : v_vars[v]) nr.flip_bit(nv + 1);
            }
            for (int pc = 1 + D; pc < n_cols2; ++pc) {
                if (!qr.test_bit(pc)) continue;
                int v1 = col_to_pair[pc].first;
                int v2 = col_to_pair[pc].second;
                uint8_t c1 = v_const[v1], c2 = v_const[v2];
                if (c1 && c2) nr.flip_bit(0);
                if (c2) for (int a : v_vars[v1]) nr.flip_bit(a + 1);
                if (c1) for (int b : v_vars[v2]) nr.flip_bit(b + 1);
                for (int a : v_vars[v1]) {
                    for (int b : v_vars[v2]) {
                        if (a == b) nr.flip_bit(a + 1);
                        else nr.flip_bit(nxt.pair_col[a * D_new + b]);
                    }
                }
            }
            nxt.insert(std::move(nr));
            if (nxt.is_unsat()) return nxt;
        }
        return nxt;
    }

    // Fast quad-only XL3 pass on the sparsest `max_q` quadratics when q >> D!
    bool try_quad_xl3_close(int max_q = 120) {
        if (is_unsat()) return true;
        int q_cnt = count_quad();
        if (q_cnt == 0 || D <= 2) return false;

        // Collect all quadratic rows and sort by popcount (sparsest first!)
        std::vector<std::pair<int, int>> q_rows;
        q_rows.reserve(q_cnt);
        for (int c = 1 + D; c < n_cols2; ++c) {
            if (piv_col[c] >= 0) {
                const BitRow& br = piv_vec[piv_col[c]];
                int w = 0;
                for (u64 x : br.w) w += __builtin_popcountll(x);
                q_rows.emplace_back(w, piv_col[c]);
            }
        }
        std::sort(q_rows.begin(), q_rows.end());
        if ((int)q_rows.size() > max_q) q_rows.resize(max_q);

        // Extract sparse representation of chosen quadratics
        struct QSp { bool d0; std::vector<int> d1; std::vector<std::pair<int, int>> d2; };
        std::vector<QSp> qs(q_rows.size());
        for (size_t i = 0; i < q_rows.size(); ++i) {
            const BitRow& br = piv_vec[q_rows[i].second];
            qs[i].d0 = br.test_bit(0);
            for (int v = 0; v < D; ++v) if (br.test_bit(v + 1)) qs[i].d1.push_back(v);
            for (int c = 1 + D; c < n_cols2; ++c) if (br.test_bit(c)) qs[i].d2.push_back(col_to_pair[c]);
        }

        // Map deg-3 monomials on the fly; cols 0..n_cols2-1 are deg<=2, cols >= n_cols2 are deg-3!
        int n_d3_max = D * (D - 1) * (D - 2) / 6;
        int tot_cols = n_cols2 + n_d3_max;
        size_t nw_tot = (tot_cols + 63) / 64;
        std::vector<int> piv3_col(tot_cols, -1);
        std::vector<BitRow> piv3_vec;
        piv3_vec.reserve(q_rows.size() * D + q_cnt);

        // Precompute (a,b,c) -> deg3 col index
        std::vector<int> t_off(D * D, 0);
        {
            int cur = n_cols2;
            for (int a = 0; a < D; ++a) {
                for (int b = a + 1; b < D; ++b) {
                    t_off[a * D + b] = cur;
                    cur += (D - 1 - b);
                }
            }
        }
        auto triple_col = [&](int a, int b, int c) -> int {
            if (a > b) std::swap(a, b);
            if (b > c) std::swap(b, c);
            if (a > b) std::swap(a, b);
            return t_off[a * D + b] + (c - b - 1);
        };

        auto ins3 = [&](BitRow v) -> bool {
            v.recompute_lead();
            while (v.lead >= 0) {
                int p = piv3_col[v.lead];
                if (p >= 0) {
                    v.xor_with(piv3_vec[p]);
                    v.recompute_lead();
                } else {
                    piv3_col[v.lead] = (int)piv3_vec.size();
                    if (v.lead == 0) return true; // 1 = 0!
                    piv3_vec.push_back(std::move(v));
                    return false;
                }
            }
            return false;
        };

        // Insert ALL existing deg<=2 pivots first!
        for (const auto& br : piv_vec) {
            BitRow v(nw_tot);
            for (size_t wi = 0; wi < nw2; ++wi) v.w[wi] = br.w[wi];
            if (ins3(std::move(v))) return true;
        }

        // Multiply sparsest quadratics by x_j (j = 0..D-1)
        for (size_t qi = 0; qi < qs.size(); ++qi) {
            const auto& q = qs[qi];
            for (int j = 0; j < D; ++j) {
                BitRow v(nw_tot);
                if (q.d0) v.flip_bit(j + 1);
                for (int a : q.d1) v.flip_bit(a == j ? j + 1 : pair_col[a * D + j]);
                for (const auto& ab : q.d2) {
                    if (j == ab.first || j == ab.second) v.flip_bit(pair_col[ab.first * D + ab.second]);
                    else v.flip_bit(triple_col(ab.first, ab.second, j));
                }
                if (ins3(std::move(v))) return true;
            }
        }
        // Copy back ALL new deg<=2 eqs (both new linears AND new quadratics!) from piv3_col[1..n_cols2-1]!
        int added_le2 = 0;
        for (int c = 1; c < n_cols2; ++c) {
            if (piv3_col[c] >= 0 && piv_col[c] < 0) {
                BitRow v(nw2);
                for (size_t wi = 0; wi < nw2; ++wi) v.w[wi] = piv3_vec[piv3_col[c]].w[wi];
                insert(std::move(v));
                added_le2++;
                if (is_unsat()) return true;
            }
        }
        return is_unsat() || (added_le2 > 0);
    }
};

int main(int argc, char** argv) {
    if (argc < 2) {
        std::cerr << "Usage: " << argv[0] << " <parent.bin> [--no-qxl3]\n";
        return 1;
    }
    bool do_qxl3 = true;
    for (int ai = 2; ai < argc; ++ai) {
        if (std::string(argv[ai]) == "--no-qxl3") do_qxl3 = false;
    }
    auto t_start = std::chrono::steady_clock::now();
    FILE* f = fopen(argv[1], "rb");
    if (!f) { perror("fopen"); return 1; }

    int32_t hdr[5];
    if (fread(hdr, sizeof(int32_t), 5, f) != 5) return 2;
    int D_act = hdr[0], D_free = hdr[1], n_q = hdr[2], n_c = hdr[3], n_leaves = hdr[4];

    std::vector<u32> eps_mask(D_act);
    std::vector<std::vector<int>> free_bits(D_act);
    for (int v = 0; v < D_act; ++v) {
        int32_t k = 0;
        if (fread(&eps_mask[v], sizeof(u32), 1, f) != 1) return 3;
        if (fread(&k, sizeof(int32_t), 1, f) != 1) return 3;
        free_bits[v].resize(k);
        if (k > 0 && fread(free_bits[v].data(), sizeof(int32_t), k, f) != (size_t)k) return 3;
    }
    std::vector<u32> z_roots(n_leaves);
    if (n_leaves > 0 && fread(z_roots.data(), sizeof(u32), n_leaves, f) != (size_t)n_leaves) return 4;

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

    // Step 1: Build shared M_top ONCE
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
            for (const auto& kv : acc3) if (kv.second) sparse_top[ci].push_back(get_id3(kv.first));
        }
    }
    int r_cursor = n_c;
    for (int qi = 0; qi < n_q; ++qi) {
        const auto& q2 = q_top2[qi];
        for (int j = 0; j < D_free; ++j) {
            auto& cols = sparse_top[r_cursor++];
            cols.reserve(q2.size());
            for (const auto& ab : q2) {
                if (j != ab.first && j != ab.second) cols.push_back(get_id3(pack3(ab.first, ab.second, j)));
            }
        }
    }

    int n_cols3 = (int)mon3_id.size();
    size_t nw3 = (n_cols3 + 63) / 64;
    size_t nwc = (n_rows + 63) / 64;

    std::vector<int> piv_of_col(n_cols3, -1);
    std::vector<BitRow> piv_vec, piv_comb;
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
                piv_of_col[v.lead] = (int)piv_vec.size();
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
                    idxs.push_back((int)((wi << 6) + __builtin_ctzll(x)));
                    x &= (x - 1);
                }
            }
            kernel_combs.push_back(std::move(idxs));
        }
        next_row:;
    }
    double t_top_s = std::chrono::duration<double>(std::chrono::steady_clock::now() - t_top0).count();

    // Step 2: OpenMP parallel specialization + Iterated Linear Cascade + Quad-XL3 Closure!
    auto t_spec0 = std::chrono::steady_clock::now();
    int unsat_r1 = 0, unsat_lin = 0, unsat_qxl3 = 0;
    std::vector<int> surv_D(n_leaves, -1), surv_Q(n_leaves, -1);

    #pragma omp parallel for schedule(dynamic) reduction(+:unsat_r1,unsat_lin,unsat_qxl3)
    for (int lf = 0; lf < n_leaves; ++lf) {
        u32 zr = z_roots[lf];
        std::vector<uint8_t> c_bit(D_act);
        for (int v = 0; v < D_act; ++v) c_bit[v] = (uint8_t)(__builtin_popcount(eps_mask[v] & zr) & 1);

        Deg2Sys sys(D_free);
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
                            else br.flip_bit(sys.pair_col[a * D_free + b]);
                        }
                    }
                } else {
                    int v1 = (int)(m & 0xFF) - 1;
                    int v2 = (int)((m >> 8) & 0xFF) - 1;
                    int v3 = (int)((m >> 16) & 0xFF) - 1;
                    uint8_t c1 = c_bit[v1], c2 = c_bit[v2], c3 = c_bit[v3];
                    const auto& f1 = free_bits[v1];
                    const auto& f2 = free_bits[v2];
                    const auto& f3 = free_bits[v3];
                    if (c1 && c2 && c3) br.flip_bit(0);
                    if (c2 && c3) for (int a : f1) br.flip_bit(a + 1);
                    if (c1 && c3) for (int b : f2) br.flip_bit(b + 1);
                    if (c1 && c2) for (int c : f3) br.flip_bit(c + 1);
                    if (c3) for (int a : f1) for (int b : f2) br.flip_bit(a == b ? a + 1 : sys.pair_col[a * D_free + b]);
                    if (c2) for (int a : f1) for (int c : f3) br.flip_bit(a == c ? a + 1 : sys.pair_col[a * D_free + c]);
                    if (c1) for (int b : f2) for (int c : f3) br.flip_bit(b == c ? b + 1 : sys.pair_col[b * D_free + c]);
                    for (int a : f1) {
                        for (int b : f2) {
                            if (a == b) {
                                for (int c : f3) br.flip_bit(a == c ? a + 1 : sys.pair_col[a * D_free + c]);
                            } else {
                                for (int c : f3) if (c == a || c == b) br.flip_bit(sys.pair_col[a * D_free + b]);
                            }
                        }
                    }
                }
            }
        };

        std::vector<BitRow> base_le2(n_rows, BitRow(sys.nw2));
        for (int ci = 0; ci < n_c; ++ci) subst_poly_le2(p_cubs[ci], base_le2[ci]);
        std::vector<BitRow> q_le2(n_q, BitRow(sys.nw2));
        for (int qi = 0; qi < n_q; ++qi) subst_poly_le2(p_quads[qi], q_le2[qi]);

        int row_idx = n_c;
        for (int qi = 0; qi < n_q; ++qi) {
            const BitRow& qr = q_le2[qi];
            bool q_d0 = qr.test_bit(0);
            std::vector<int> q_d1;
            for (int a = 0; a < D_free; ++a) if (qr.test_bit(a + 1)) q_d1.push_back(a);
            const auto& q2 = q_top2[qi];
            for (int j = 0; j < D_free; ++j) {
                BitRow& br = base_le2[row_idx++];
                if (q_d0) br.flip_bit(j + 1);
                for (int a : q_d1) br.flip_bit(a == j ? j + 1 : sys.pair_col[a * D_free + j]);
                for (const auto& ab : q2) {
                    if (j == ab.first || j == ab.second) br.flip_bit(sys.pair_col[ab.first * D_free + ab.second]);
                }
            }
        }

        for (int qi = 0; qi < n_q; ++qi) sys.insert(q_le2[qi]);
        for (const auto& idxs : kernel_combs) {
            BitRow acc(sys.nw2);
            for (int ri : idxs) acc.xor_with(base_le2[ri]);
            sys.insert(std::move(acc));
        }

        if (sys.is_unsat()) {
            unsat_r1++;
            continue;
        }

        // Iterated linear-substitution cascade!
        while (!sys.is_unsat() && sys.count_lin() > 0) {
            sys = sys.substitute_linears();
        }
        if (sys.is_unsat()) {
            unsat_lin++;
            continue;
        }

        // If super-overdetermined (e.g. q >= 3 * D), run quad-only XL3 + linear cascade to 1=0!
        if (do_qxl3 && sys.count_quad() >= 3 * sys.D) {
            for (int iter = 0; iter < 15 && !sys.is_unsat(); ++iter) {
                int qcap = (sys.D <= 52) ? 450 : 140;
                bool progressed = sys.try_quad_xl3_close(qcap);
                if (sys.is_unsat()) break;
                while (!sys.is_unsat() && sys.count_lin() > 0) sys = sys.substitute_linears();
                if (!progressed && sys.count_lin() == 0) break;
            }
            if (sys.is_unsat()) {
                unsat_qxl3++;
                continue;
            }
        }
        surv_D[lf] = sys.D;
        surv_Q[lf] = sys.count_quad();
    }

    double t_spec_s = std::chrono::duration<double>(std::chrono::steady_clock::now() - t_spec0).count();
    double t_tot_s = std::chrono::duration<double>(std::chrono::steady_clock::now() - t_start).count();
    int total_unsat = unsat_r1 + unsat_lin + unsat_qxl3;
    int first_surv_D = -1, first_surv_Q = -1;
    for (int i = 0; i < n_leaves; ++i) {
        if (surv_D[i] >= 0) { first_surv_D = surv_D[i]; first_surv_Q = surv_Q[i]; break; }
    }

    printf("{\"D_act\":%d,\"D_free\":%d,\"n_q\":%d,\"n_c\":%d,\"n_leaves\":%d,\"ker_top\":%zu,"
           "\"m_top_s\":%.4f,\"spec_total_s\":%.4f,\"cpp_total_s\":%.4f,"
           "\"unsat_total\":%d,\"unsat_r1\":%d,\"unsat_lin\":%d,\"unsat_qxl3\":%d,"
           "\"surv\":%d,\"sample_surv_D\":%d,\"sample_surv_Q\":%d,\"surv_roots\":[",
           D_act, D_free, n_q, n_c, n_leaves, kernel_combs.size(),
           t_top_s, t_spec_s, t_tot_s,
           total_unsat, unsat_r1, unsat_lin, unsat_qxl3,
           n_leaves - total_unsat, first_surv_D, first_surv_Q);
    bool first_p = true;
    for (int i = 0; i < n_leaves; ++i) {
        if (surv_D[i] >= 0) {
            if (!first_p) printf(",");
            printf("%u", z_roots[i]);
            first_p = false;
        }
    }
    printf("]}\n");
    return 0;
}
