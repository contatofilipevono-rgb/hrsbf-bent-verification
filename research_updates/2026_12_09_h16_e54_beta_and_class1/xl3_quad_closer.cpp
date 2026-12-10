// Zero-Trust C++ OpenMP 1-Shot Degree-3 XL (q_i * x_j) UNSAT Closer for Quadratic-Collapsed Nodes (cubs == 0)!
// Input binary file:
//   int32 D (number of active vars, <= 64)
//   int32 n_q (number of quadratics)
//   for each q in 0..n_q-1:
//     int32 len
//     uint32[len] packed monomials (each byte = var idx 0..D-1, 0xFF = unused; 0xFFFFFFFF = const 1)
// Output JSON line: {"unsat": true/false, "rank": ..., "n_cols": ..., "rows_used": ..., "time_s": ...}

#include <algorithm>
#include <chrono>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <vector>

static inline void unpack_mon(uint32_t pm, int out[3], int &deg) {
    deg = 0;
    for (int k = 0; k < 3; ++k) {
        int b = (int)((pm >> (8 * k)) & 0xFFu);
        if (b != 0) out[deg++] = b - 1;  // g55.pack_mon uses 1-based var indices, 0 = unused / const 1!
    }
}

int main(int argc, char **argv) {
    if (argc < 2) {
        std::fprintf(stderr, "Usage: %s <input.bin>\n", argv[0]);
        return 2;
    }
    auto t0 = std::chrono::steady_clock::now();
    FILE *fp = std::fopen(argv[1], "rb");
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
    //   0             : constant 1 (lowest bit! So if pivot == 0 => 1 == 0 => UNSAT!)
    //   1 .. D        : linear x_i
    //   1+D .. +C(D,2): quadratic x_a x_b (a < b)
    //   rest          : cubic x_a x_b x_c (a < b < c)
    // Wait: to detect 1 == 0 via top-down pivot elimination, put const 1 at col 0 (LOWEST index)
    // and eliminate from HIGHEST col down to 0! Then pivot at col 0 means row == [const 1] => 1 == 0!
    std::vector<int> pair_off(D + 1, 0);
    int n_pair = 0;
    for (int a = 0; a < D; ++a) {
        pair_off[a] = n_pair;
        n_pair += (D - 1 - a);
    }
    auto col_lin = [&](int a) -> int { return 1 + a; };
    auto col_deg2 = [&](int a, int b) -> int {
        if (a > b) std::swap(a, b);
        return 1 + D + pair_off[a] + (b - a - 1);
    };

    // Build cubic index lookup table (fast O(1) via prefix sums)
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
        // offset of (b, c) inside {a+1 .. D-1}
        int rb = b - a - 1;
        int rem = D - 1 - a;
        int off_b = rb * (2 * rem - rb - 1) / 2;
        return 1 + D + n_pair + tri_off_a[a] + off_b + (c - b - 1);
    };

    int n_cols = 1 + D + n_pair + n_tri;
    int nw = (n_cols + 63) / 64;

    // Pivot table: piv_idx[col] = index in piv_rows (-1 if empty)
    std::vector<int> piv_idx(n_cols, -1);
    std::vector<std::vector<uint64_t>> piv_rows;
    piv_rows.reserve(std::min(n_cols + 16, 45000));

    std::vector<uint64_t> row(nw, 0ULL);
    auto set_bit = [&](int c) { row[c >> 6] ^= (1ULL << (c & 63)); };

    auto insert_row = [&]() -> bool {
        // Find highest set bit and reduce!
        for (int w = nw - 1; w >= 0; --w) {
            uint64_t x = row[w];
            while (x) {
                int bit = 63 - __builtin_clzll(x);
                int col = (w << 6) + bit;
                int pi = piv_idx[col];
                if (pi >= 0) {
                    const uint64_t *pr = piv_rows[pi].data();
                    for (int k = 0; k <= w; ++k) row[k] ^= pr[k];
                    x = row[w];
                } else {
                    if (col == 0) return true;  // 1 == 0 => CERTIFIED UNSAT!!
                    piv_idx[col] = (int)piv_rows.size();
                    piv_rows.emplace_back(row.begin(), row.begin() + w + 1);
                    return false;
                }
            }
        }
        return false;
    };

    bool unsat = false;
    int rows_used = 0;

    // 1. Insert original quadratics q_i
    for (int q = 0; q < n_q && !unsat; ++q) {
        std::fill(row.begin(), row.end(), 0ULL);
        if (qs[q].c0) set_bit(0);
        for (int a : qs[q].lin) set_bit(col_lin(a));
        for (auto &ab : qs[q].deg2) set_bit(col_deg2(ab.first, ab.second));
        rows_used++;
        if (insert_row()) unsat = true;
    }

    // 2. Insert q_i * x_j (Boolean ring: x_j^2 = x_j)
    int max_rows = (int)(1.35 * n_cols) + 500;
    for (int q = 0; q < n_q && !unsat && rows_used < max_rows; ++q) {
        const auto &Q = qs[q];
        for (int j = 0; j < D && !unsat && rows_used < max_rows; ++j) {
            std::fill(row.begin(), row.end(), 0ULL);
            if (Q.c0) set_bit(col_lin(j));
            for (int a : Q.lin) {
                if (a == j) set_bit(col_lin(j));
                else set_bit(col_deg2(a, j));
            }
            for (auto &ab : Q.deg2) {
                int a = ab.first, b = ab.second;
                if (j == a || j == b) set_bit(col_deg2(a, b));
                else set_bit(col_deg3(a, b, j));
            }
            rows_used++;
            if (insert_row()) unsat = true;
        }
    }

    double dt = std::chrono::duration<double>(std::chrono::steady_clock::now() - t0).count();
    std::printf("{\"unsat\": %s, \"rank\": %zu, \"n_cols\": %d, \"rows_used\": %d, \"time_s\": %.4f}\n",
                unsat ? "true" : "false", piv_rows.size(), n_cols, rows_used, dt);
    return 0;
}
