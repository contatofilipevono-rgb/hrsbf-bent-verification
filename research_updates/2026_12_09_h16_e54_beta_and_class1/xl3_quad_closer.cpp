// Zero-Trust C++ OpenMP + 4-bit M4RI 1-Shot Degree-3 XL (q_i * x_j) UNSAT Closer for Quadratic-Collapsed Nodes (cubs == 0)!
// Input binary file:
//   int32 D (number of active vars, <= 64)
//   int32 n_q (number of quadratics)
//   for each q in 0..n_q-1:
//     int32 len
//     uint32[len] packed monomials (1-based var indices in each byte, 0 = unused / const 1)
// Output JSON line: {"unsat": true/false, "rank": ..., "n_cols": ..., "rows_used": ..., "time_s": ...}
//
// Usage: xl3_quad_closer <input.bin> [--emit-witness <out.json>]
//
// --emit-witness (optional; without it the compiled hot loops are the same as before, via if constexpr):
//   every pushed row is a "source", numbered in push order and identified by a pair [s, j]:
//     s <  n_q : original quadratic q_s ; j = -1 for q_s itself, j >= 0 for x_j * q_s
//     s >= n_q : drop number (s - n_q) ; the row is x_j * drop (j >= 0)
//   Each row carries a bit-tag of the sources it is the XOR of; tags follow every XOR of the
//   M4RI phase A tables and of phase B. If the constant 1 is reached, <out.json> receives
//     {"format": "xl3-iter-witness/1", "input_fnv1a64": ..., "D": ..., "n_q": ..., "pass": ...,
//      "drops": [{"id": k, "pass": p, "support": [[s, j], ...]}, ...],
//      "final": [[s, j], ...]}
//   where each listed drop (only those needed) is the XOR of its support (degree <= 2) and the
//   XOR of "final" is exactly the constant 1, all in F2[x]/(x_i^2 + x_i).
//   Check it with verify_xl3_witness.py <input.bin> <out.json>.

#include <algorithm>
#include <chrono>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <type_traits>
#include <vector>
#ifdef _OPENMP
#include <omp.h>
#endif

static inline void unpack_mon(uint32_t pm, int out[3], int &deg) {
    deg = 0;
    for (int k = 0; k < 3; ++k) {
        int b = (int)((pm >> (8 * k)) & 0xFFu);
        if (b != 0) out[deg++] = b - 1;  // g55.pack_mon uses 1-based var indices, 0 = unused / const 1!
    }
}

static uint64_t fnv1a64_file(const char *path) {
    uint64_t h = 0xcbf29ce484222325ULL;  // FNV-1a 64 offset basis
    FILE *f = std::fopen(path, "rb");
    if (!f) return 0;
    unsigned char buf[1 << 16];
    size_t n;
    while ((n = std::fread(buf, 1, sizeof buf, f)) > 0)
        for (size_t i = 0; i < n; ++i) { h ^= buf[i]; h *= 0x100000001b3ULL; }
    std::fclose(f);
    return h;
}

int main(int argc, char **argv) {
    const char *in_path = nullptr, *wit_path = nullptr;
    for (int i = 1; i < argc; ++i) {
        if (std::strcmp(argv[i], "--emit-witness") == 0 && i + 1 < argc) wit_path = argv[++i];
        else if (!in_path) in_path = argv[i];
        else { in_path = nullptr; break; }
    }
    if (!in_path) {
        std::fprintf(stderr, "Usage: %s <input.bin> [--emit-witness <out.json>]\n", argv[0]);
        return 2;
    }
    const bool TRACK = (wit_path != nullptr);
    auto t0 = std::chrono::steady_clock::now();
    FILE *fp = std::fopen(in_path, "rb");
    if (!fp) {
        std::perror("fopen");
        return 2;
    }
    int32_t D = 0, n_q = 0;
    if (std::fread(&D, 4, 1, fp) != 1 || std::fread(&n_q, 4, 1, fp) != 1) return 2;

    struct Quad {
        bool c0 = false;
        std::vector<int> lin;
        std::vector<std::pair<int, int>> deg2;
    };
    std::vector<Quad> qs(n_q);
    for (int q = 0; q < n_q; ++q) {
        int32_t len = 0;
        if (std::fread(&len, 4, 1, fp) != 1) return 2;
        std::vector<uint32_t> mons(len);
        if (len > 0 && std::fread(mons.data(), 4, len, fp) != (size_t)len) return 2;
        for (uint32_t pm : mons) {
            int v[3], deg = 0;
            unpack_mon(pm, v, deg);
            if (deg == 0) qs[q].c0 ^= true;
            else if (deg == 1) qs[q].lin.push_back(v[0]);
            else if (deg == 2) {
                int a = v[0], b = v[1];
                if (a > b) std::swap(a, b);
                qs[q].deg2.push_back({a, b});
            }
        }
    }
    std::fclose(fp);

    // Column indexing:
    //   0             : constant 1 (lowest bit! Pivot at col 0 => 1 == 0 => CERTIFIED UNSAT!)
    //   1 .. D        : linear x_i
    //   1+D .. +C(D,2): quadratic x_a x_b (a < b)
    //   rest          : cubic x_a x_b x_c (a < b < c)
    std::vector<int> pair_off(D + 1, 0);
    int n_pair = 0;
    for (int a = 0; a < D; ++a) {
        pair_off[a] = n_pair;
        n_pair += (D - 1 - a);
    }
    int deg2_end = 1 + D + n_pair;
    std::vector<std::pair<int, int>> col_to_pair(n_pair);
    for (int a = 0; a < D; ++a) {
        for (int b = a + 1; b < D; ++b) {
            col_to_pair[pair_off[a] + (b - a - 1)] = {a, b};
        }
    }
    auto col_lin = [&](int a) -> int { return 1 + a; };
    auto col_deg2 = [&](int a, int b) -> int {
        if (a > b) std::swap(a, b);
        return 1 + D + pair_off[a] + (b - a - 1);
    };

    std::vector<int> tri_off_a(D + 1, 0);
    int n_tri = 0;
    for (int a = 0; a < D; ++a) {
        tri_off_a[a] = n_tri;
        int rem = D - 1 - a;
        n_tri += rem * (rem - 1) / 2;
    }
    auto col_deg3 = [&](int a, int b, int c) -> int {
        if (a > b) std::swap(a, b);
        if (b > c) std::swap(b, c);
        if (a > b) std::swap(a, b);
        int rb = b - a - 1;
        int rem = D - 1 - a;
        int off_b = rb * (2 * rem - rb - 1) / 2;
        return 1 + D + n_pair + tri_off_a[a] + off_b + (c - b - 1);
    };

    int n_cols = 1 + D + n_pair + n_tri;
    int nw = (n_cols + 63) / 64;
    int n_nib = (n_cols + 3) / 4;

    std::vector<int> piv_idx(n_cols, -1);
    std::vector<std::vector<uint64_t>> piv_rows;
    piv_rows.reserve(std::min(n_cols + 16, 45000));

    // 4-bit M4RI + OpenMP Batch Reduction
    const int BATCH = 512;
    std::vector<uint64_t> batch((size_t)BATCH * nw, 0ULL);
    std::vector<uint64_t> T_buf(16ULL * nw, 0ULL);
    std::vector<uint64_t> basis_buf(4ULL * nw, 0ULL);
    int b_cnt = 0;
    bool unsat = false;
    int rows_used = 0;

    // ---- witness tracking state (allocated only with --emit-witness) ----
    int nwt = 0;                                  // words per source tag
    std::vector<std::vector<uint64_t>> piv_tags;  // tag of every pivot row (immutable once inserted)
    std::vector<uint64_t> batch_tag, T_tag, basis_tag, final_tag;
    std::vector<int32_t> src_parent, src_j;       // source t -> [s, j]
    std::vector<int> drop_piv, drop_pass;         // drop k -> pivot index, pass that produced it
    auto ensure_tag_width = [&](long long n_sources) {
        int need = (int)((n_sources + 63) / 64);
        if (need <= nwt) return;                  // called only when the batch is empty
        nwt = need;
        batch_tag.assign((size_t)BATCH * nwt, 0ULL);
        T_tag.assign(16ULL * nwt, 0ULL);
        basis_tag.assign(4ULL * nwt, 0ULL);
    };
    if (TRACK) piv_tags.reserve(std::min(n_cols + 16, 45000));

    auto flush_impl = [&](auto track_tag) {
        constexpr bool TR = decltype(track_tag)::value;
        if (b_cnt == 0 || unsat) {
            b_cnt = 0;
            return;
        }
        // Phase A: Reduce all b_cnt batch rows against all existing pivots via 4-bit M4RI + OpenMP
        if (!piv_rows.empty()) {
            for (int nib = n_nib - 1; nib >= 0; --nib) {
                int c0 = nib << 2;
                int c_end = std::min(c0 + 4, n_cols);
                int b_pos[4];
                int p_ids[4];
                int p_cnt = 0;
                unsigned active_mask = 0;
                // Collect pivots in descending bit order
                for (int c = c_end - 1; c >= c0; --c) {
                    if (piv_idx[c] >= 0) {
                        b_pos[p_cnt] = c - c0;
                        p_ids[p_cnt] = piv_idx[c];
                        active_mask |= (1u << (c - c0));
                        p_cnt++;
                    }
                }
                if (p_cnt == 0) continue;

                int w_max = (c_end - 1) >> 6;
                int w_len = w_max + 1;
                int shift = c0 & 63;

                // Copy pivots into basis_buf and locally echelonize within this nibble
                for (int k = 0; k < p_cnt; ++k) {
                    uint64_t *bk = basis_buf.data() + (size_t)k * w_len;
                    const auto &pr = piv_rows[p_ids[k]];
                    std::memcpy(bk, pr.data(), (size_t)w_len * sizeof(uint64_t));
                    if constexpr (TR) {
                        uint64_t *tk = basis_tag.data() + (size_t)k * nwt;
                        const auto &pt = piv_tags[p_ids[k]];
                        std::memset(tk, 0, (size_t)nwt * sizeof(uint64_t));
                        std::memcpy(tk, pt.data(), pt.size() * sizeof(uint64_t));
                    }
                }
                for (int k = 0; k < p_cnt; ++k) {
                    uint64_t *bk = basis_buf.data() + (size_t)k * w_len;
                    for (int j = k + 1; j < p_cnt; ++j) {
                        if ((bk[w_max] >> (shift + b_pos[j])) & 1ULL) {
                            const uint64_t *bj = basis_buf.data() + (size_t)j * w_len;
                            for (int w = 0; w < w_len; ++w) bk[w] ^= bj[w];
                            if constexpr (TR) {
                                uint64_t *tk = basis_tag.data() + (size_t)k * nwt;
                                const uint64_t *tj = basis_tag.data() + (size_t)j * nwt;
                                for (int w = 0; w < nwt; ++w) tk[w] ^= tj[w];
                            }
                        }
                    }
                }

                // Build 4-bit lookup table T_buf for all subsets of active_mask
                std::memset(T_buf.data(), 0, (size_t)w_len * sizeof(uint64_t));
                if constexpr (TR) std::memset(T_tag.data(), 0, (size_t)nwt * sizeof(uint64_t));
                unsigned filled[16];
                int n_filled = 1;
                filled[0] = 0;
                for (int k = 0; k < p_cnt; ++k) {
                    unsigned bit_k = 1u << b_pos[k];
                    const uint64_t *bk = basis_buf.data() + (size_t)k * w_len;
                    int cur_n = n_filled;
                    for (int i = 0; i < cur_n; ++i) {
                        unsigned m_old = filled[i];
                        unsigned m_new = m_old | bit_k;
                        const uint64_t *src = T_buf.data() + (size_t)m_old * w_len;
                        uint64_t *dst = T_buf.data() + (size_t)m_new * w_len;
                        for (int w = 0; w < w_len; ++w) dst[w] = src[w] ^ bk[w];
                        if constexpr (TR) {
                            const uint64_t *ts = T_tag.data() + (size_t)m_old * nwt;
                            uint64_t *td = T_tag.data() + (size_t)m_new * nwt;
                            const uint64_t *tk = basis_tag.data() + (size_t)k * nwt;
                            for (int w = 0; w < nwt; ++w) td[w] = ts[w] ^ tk[w];
                        }
                        filled[n_filled++] = m_new;
                    }
                }

                // Parallel XOR across all rows in the batch!
                #pragma omp parallel for schedule(static) if (b_cnt >= 32)
                for (int r = 0; r < b_cnt; ++r) {
                    uint64_t *br = batch.data() + (size_t)r * nw;
                    unsigned m = (unsigned)((br[w_max] >> shift) & 0xFu) & active_mask;
                    if (m) {
                        const uint64_t *tr = T_buf.data() + (size_t)m * w_len;
                        for (int w = 0; w < w_len; ++w) br[w] ^= tr[w];
                        if constexpr (TR) {
                            uint64_t *bt = batch_tag.data() + (size_t)r * nwt;
                            const uint64_t *tt = T_tag.data() + (size_t)m * nwt;
                            for (int w = 0; w < nwt; ++w) bt[w] ^= tt[w];
                        }
                    }
                }
            }
        }

        // Phase B: Sequentially insert the reduced batch rows (reducing against same-batch pivots)
        for (int r = 0; r < b_cnt && !unsat; ++r) {
            uint64_t *br = batch.data() + (size_t)r * nw;
            for (int w = nw - 1; w >= 0; --w) {
                uint64_t x = br[w];
                while (x) {
                    int bit = 63 - __builtin_clzll(x);
                    int col = (w << 6) + bit;
                    int pi = piv_idx[col];
                    if (pi >= 0) {
                        const uint64_t *pr = piv_rows[pi].data();
                        for (int k = 0; k <= w; ++k) br[k] ^= pr[k];
                        if constexpr (TR) {
                            uint64_t *bt = batch_tag.data() + (size_t)r * nwt;
                            const auto &pt = piv_tags[pi];
                            for (size_t k = 0; k < pt.size(); ++k) bt[k] ^= pt[k];
                        }
                        x = br[w];
                    } else {
                        if (col == 0) {
                            unsat = true;
                            if constexpr (TR) {
                                const uint64_t *bt = batch_tag.data() + (size_t)r * nwt;
                                final_tag.assign(bt, bt + nwt);
                            }
                            break;
                        }
                        piv_idx[col] = (int)piv_rows.size();
                        piv_rows.emplace_back(br, br + w + 1);
                        if constexpr (TR) {
                            const uint64_t *bt = batch_tag.data() + (size_t)r * nwt;
                            piv_tags.emplace_back(bt, bt + nwt);
                        }
                        w = -1;
                        break;
                    }
                }
            }
        }
        b_cnt = 0;
    };
    auto flush_batch = [&]() {
        if (TRACK) flush_impl(std::true_type{});
        else flush_impl(std::false_type{});
    };

    auto push_row_start = [&](int parent, int j) -> uint64_t * {
        uint64_t *br = batch.data() + (size_t)b_cnt * nw;
        std::memset(br, 0, (size_t)nw * sizeof(uint64_t));
        if (TRACK) {
            uint64_t *bt = batch_tag.data() + (size_t)b_cnt * nwt;
            std::memset(bt, 0, (size_t)nwt * sizeof(uint64_t));
            bt[rows_used >> 6] ^= (1ULL << (rows_used & 63));   // source id = push order
            src_parent.push_back(parent);
            src_j.push_back(j);
        }
        return br;
    };
    auto set_bit = [&](uint64_t *br, int c) { br[c >> 6] ^= (1ULL << (c & 63)); };
    auto push_row_end = [&]() {
        rows_used++;
        b_cnt++;
        if (b_cnt == BATCH) flush_batch();
    };

    // 1. Insert original quadratics q_i
    if (TRACK) ensure_tag_width((long long)n_q * (1 + D));
    for (int q = 0; q < n_q && !unsat; ++q) {
        uint64_t *br = push_row_start(q, -1);
        if (qs[q].c0) set_bit(br, 0);
        for (int a : qs[q].lin) set_bit(br, col_lin(a));
        for (auto &ab : qs[q].deg2) set_bit(br, col_deg2(ab.first, ab.second));
        push_row_end();
    }
    flush_batch();

    // Helper: unpack a degree<=2 pivot row back into a Quad for incremental XL3-ITER passes
    auto unpack_piv_quad = [&](int pi) -> Quad {
        Quad Q;
        const auto &pr = piv_rows[pi];
        for (size_t w = 0; w < pr.size(); ++w) {
            uint64_t x = pr[w];
            while (x) {
                int bit = __builtin_ctzll(x);
                int col = ((int)w << 6) + bit;
                x &= x - 1;
                if (col == 0) Q.c0 ^= true;
                else if (col <= D) Q.lin.push_back(col - 1);
                else if (col < deg2_end) Q.deg2.push_back(col_to_pair[col - 1 - D]);
            }
        }
        return Q;
    };

    // 2. Gen 100 (XL3-ITER): Incremental multi-pass q_i * x_j (up to 3 passes).
    // Pass 1 multiplies original quadratics; Pass 2 & 3 multiply ONLY newly-discovered degree<=2 drops!
    // Closes D=64, n_q=378 (ratio 0.553) in 1 shot without branching!
    std::vector<uint8_t> deg2_mult(deg2_end, 0);
    for (int c = 1; c < deg2_end; ++c) {
        if (piv_idx[c] >= 0) deg2_mult[c] = 1;
    }

    int passes_done = 0;
    std::vector<Quad> cur_qs = qs;
    std::vector<int> cur_ids(n_q);                // parent id [s] of each multiplied polynomial
    for (int q = 0; q < n_q; ++q) cur_ids[q] = q;
    const int MAX_PASSES = 3;
    for (int pass = 1; pass <= MAX_PASSES && !unsat && !cur_qs.empty(); ++pass) {
        passes_done = pass;
        if (TRACK) ensure_tag_width((long long)rows_used + (long long)cur_qs.size() * D);
        for (size_t q = 0; q < cur_qs.size() && !unsat; ++q) {
            const auto &Q = cur_qs[q];
            for (int j = 0; j < D && !unsat; ++j) {
                uint64_t *br = push_row_start(cur_ids[q], j);
                if (Q.c0) set_bit(br, col_lin(j));
                for (int a : Q.lin) {
                    if (a == j) set_bit(br, col_lin(j));
                    else set_bit(br, col_deg2(a, j));
                }
                for (auto &ab : Q.deg2) {
                    int a = ab.first, b = ab.second;
                    if (j == a || j == b) set_bit(br, col_deg2(a, b));
                    else set_bit(br, col_deg3(a, b, j));
                }
                push_row_end();
            }
        }
        flush_batch();
        if (unsat || pass == MAX_PASSES) break;

        // Collect strictly NEW degree<=2 drops discovered in this pass
        std::vector<Quad> next_qs;
        std::vector<int> next_ids;
        bool found_new_lin = false;
        for (int c = 1; c < deg2_end; ++c) {
            if (piv_idx[c] >= 0 && !deg2_mult[c]) {
                deg2_mult[c] = 1;
                if (c <= D) found_new_lin = true;
                next_qs.push_back(unpack_piv_quad(piv_idx[c]));
                next_ids.push_back(n_q + (int)drop_piv.size());
                drop_piv.push_back(piv_idx[c]);
                drop_pass.push_back(pass);
            }
        }
        // Early-abort guard (Gen 100b): if no new linear eq AND < 20 quadratic drops, node isn't collapsing yet
        if (next_qs.empty() || (!found_new_lin && next_qs.size() < 20)) break;
        cur_qs.swap(next_qs);
        cur_ids.swap(next_ids);
    }

    double dt = std::chrono::duration<double>(std::chrono::steady_clock::now() - t0).count();
    std::printf("{\"unsat\": %s, \"rank\": %zu, \"n_cols\": %d, \"rows_used\": %d, \"passes\": %d, \"time_s\": %.4f}\n",
                unsat ? "true" : "false", piv_rows.size(), n_cols, rows_used, passes_done, dt);

    // 3. Witness: final support and the drops it needs (recursively), in source / drop-id order
    if (TRACK) {
        if (!unsat) {
            std::fprintf(stderr, "[witness] not unsat: no witness written\n");
            return 0;
        }
        auto bits_of = [](const std::vector<uint64_t> &t) {
            std::vector<int> out;
            for (size_t w = 0; w < t.size(); ++w)
                for (uint64_t x = t[w]; x; x &= x - 1) out.push_back((int)(w * 64) + __builtin_ctzll(x));
            return out;
        };
        std::vector<int> fin = bits_of(final_tag);
        std::vector<char> need(drop_piv.size(), 0);
        std::vector<int> stack;
        auto mark = [&](const std::vector<int> &sup) {
            for (int t : sup)
                if (src_parent[t] >= n_q && !need[src_parent[t] - n_q]) {
                    need[src_parent[t] - n_q] = 1;
                    stack.push_back(src_parent[t] - n_q);
                }
        };
        mark(fin);
        while (!stack.empty()) {
            int k = stack.back();
            stack.pop_back();
            mark(bits_of(piv_tags[drop_piv[k]]));
        }
        FILE *wf = std::fopen(wit_path, "w");
        if (!wf) { std::perror("fopen witness"); return 3; }
        auto put_sup = [&](const std::vector<int> &sup) {
            std::fputc('[', wf);
            for (size_t i = 0; i < sup.size(); ++i)
                std::fprintf(wf, "%s[%d,%d]", i ? "," : "", src_parent[sup[i]], src_j[sup[i]]);
            std::fputc(']', wf);
        };
        std::fprintf(wf, "{\"format\":\"xl3-iter-witness/1\",\"input_fnv1a64\":\"%016llx\",\"D\":%d,\"n_q\":%d,"
                         "\"pass\":%d,\n\"drops\":[",
                     (unsigned long long)fnv1a64_file(in_path), D, n_q, passes_done);
        bool first = true;
        for (size_t k = 0; k < drop_piv.size(); ++k) {
            if (!need[k]) continue;
            std::fprintf(wf, "%s\n{\"id\":%zu,\"pass\":%d,\"support\":", first ? "" : ",", k, drop_pass[k]);
            put_sup(bits_of(piv_tags[drop_piv[k]]));
            std::fputc('}', wf);
            first = false;
        }
        std::fprintf(wf, "],\n\"final\":");
        put_sup(fin);
        std::fprintf(wf, "}\n");
        std::fclose(wf);
    }
    return 0;
}
