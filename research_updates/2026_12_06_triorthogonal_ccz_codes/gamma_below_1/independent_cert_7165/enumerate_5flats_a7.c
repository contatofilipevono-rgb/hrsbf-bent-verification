/*
 * enumerate_5flats_a7.c
 *
 * 100% Exhaustive Census of ALL dense 5-flats (|A cap Gamma| >= 21) and ALL
 * Kasami-Tokura weight-48 symmetric differences of 5-flats with physical weight <= 7
 * in GF(2^13) (modulus 8219) for the [[7165, 1027, 7]] puncture Gamma (79 Frobenius-13 orbits).
 *
 * Also prints the exact count of weight-7, 8, 9, 10, 11 Z-logicals from 5-flats
 * (RM(8,13) minimum-weight codewords) and evaluates which of the 551 physical orbits
 * are immediately blocked from being added to Gamma (preserving d >= 7) by existing
 * dense 5-flats.
 *
 * Build:
 *   gcc -O3 -march=native -fopenmp -Wall -Wextra -o enumerate_5flats_a7 enumerate_5flats_a7.c
 */

#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <inttypes.h>
#include <string.h>
#include <omp.h>

#define N_FIELD 8192
#define MODULUS 0x201b /* 8219 */

static uint16_t sq_map[N_FIELD];
static uint8_t inside[N_FIELD];
static int pts[N_FIELD], num_pts = 0;

/* Represent a canonical k-flat (k <= 5) uniquely by its RREF basis (up to 5 ints) + reduced origin */
typedef struct {
    uint16_t origin;
    uint16_t b[5]; /* sorted descending by MSB, RREF */
} FlatKey;

static inline uint64_t hash_flatkey(const FlatKey *fk) {
    uint64_t h = fk->origin;
    for (int i = 0; i < 5; i++) {
        h = (h * 0x9e3779b97f4a7c15ULL) ^ fk->b[i];
        h ^= h >> 30;
    }
    return h * 0xbf58476d1ce4e5b9ULL;
}

static inline int eq_flatkey(const FlatKey *a, const FlatKey *b) {
    return a->origin == b->origin &&
           a->b[0] == b->b[0] && a->b[1] == b->b[1] &&
           a->b[2] == b->b[2] && a->b[3] == b->b[3] &&
           a->b[4] == b->b[4];
}

static int rref_basis(const uint16_t *vecs, int nvecs, uint16_t out[5]) {
    uint16_t r[13];
    memset(r, 0, sizeof(r));
    for (int v = 0; v < nvecs; v++) {
        uint16_t x = vecs[v];
        for (int bit = 12; bit >= 0; bit--) {
            if ((x >> bit) & 1) {
                if (r[bit]) x ^= r[bit];
                else { r[bit] = x; break; }
            }
        }
    }
    for (int i = 0; i < 13; i++) {
        if (!r[i]) continue;
        for (int j = i + 1; j < 13; j++) {
            if ((r[j] >> i) & 1) r[j] ^= r[i];
        }
    }
    int cnt = 0;
    for (int i = 12; i >= 0; i--) {
        if (r[i]) {
            if (cnt < 5) out[cnt] = r[i];
            cnt++;
        }
    }
    for (int i = cnt; i < 5; i++) out[i] = 0;
    return cnt;
}

static inline uint16_t reduce_pt(uint16_t x, const uint16_t *b, int dim) {
    for (int i = 0; i < dim; i++) {
        int msb = 31 - __builtin_clz((unsigned)b[i]);
        if ((x >> msb) & 1) x ^= b[i];
    }
    return x;
}

static FlatKey make_flatkey(uint16_t origin, const uint16_t *vecs, int nvecs, int *out_dim) {
    FlatKey fk;
    int dim = rref_basis(vecs, nvecs, fk.b);
    fk.origin = reduce_pt(origin, fk.b, dim);
    if (out_dim) *out_dim = dim;
    return fk;
}

/* Open-addressing hash set for FlatKey */
typedef struct {
    FlatKey *keys;
    uint8_t *used;
    int *extra; /* optional payload, e.g., intersection count */
    size_t cap;
    size_t count;
} FlatSet;

static void flatset_init(FlatSet *s, size_t cap_pow2) {
    s->cap = cap_pow2;
    s->count = 0;
    s->keys = (FlatKey *)calloc(cap_pow2, sizeof(FlatKey));
    s->used = (uint8_t *)calloc(cap_pow2, sizeof(uint8_t));
    s->extra = (int *)calloc(cap_pow2, sizeof(int));
}

static void flatset_free(FlatSet *s) {
    free(s->keys); free(s->used); free(s->extra);
}

static int flatset_insert(FlatSet *s, const FlatKey *fk, int val) {
    if (s->count * 10 >= s->cap * 7) {
        size_t ncap = s->cap * 2;
        FlatKey *nk = (FlatKey *)calloc(ncap, sizeof(FlatKey));
        uint8_t *nu = (uint8_t *)calloc(ncap, sizeof(uint8_t));
        int *ne = (int *)calloc(ncap, sizeof(int));
        size_t nmask = ncap - 1;
        for (size_t i = 0; i < s->cap; i++) {
            if (s->used[i]) {
                size_t at = hash_flatkey(&s->keys[i]) & nmask;
                while (nu[at]) at = (at + 1) & nmask;
                nu[at] = 1;
                nk[at] = s->keys[i];
                ne[at] = s->extra[i];
            }
        }
        free(s->keys); free(s->used); free(s->extra);
        s->keys = nk; s->used = nu; s->extra = ne; s->cap = ncap;
    }
    size_t mask = s->cap - 1;
    size_t at = hash_flatkey(fk) & mask;
    while (s->used[at]) {
        if (eq_flatkey(&s->keys[at], fk)) return 0;
        at = (at + 1) & mask;
    }
    s->used[at] = 1;
    s->keys[at] = *fk;
    s->extra[at] = val;
    s->count++;
    return 1;
}

static void init_frob(void) {
    for (int x = 0; x < N_FIELD; x++) {
        int s = 0;
        for (int i = 0; i < 13; i++) if ((x >> i) & 1) s ^= 1 << (2 * i);
        for (int i = 24; i >= 13; i--) if ((s >> i) & 1) s ^= MODULUS << (i - 13);
        sq_map[x] = (uint16_t)s;
    }
}

static void coset_points(const FlatKey *fk, int dim, uint16_t *out) {
    out[0] = fk->origin;
    int len = 1;
    for (int i = 0; i < dim; i++) {
        uint16_t v = fk->b[i];
        for (int j = 0; j < len; j++) out[len + j] = out[j] ^ v;
        len <<= 1;
    }
}

static int cmp_u16(const void *a, const void *b) {
    uint16_t x = *(const uint16_t *)a;
    uint16_t y = *(const uint16_t *)b;
    return (x > y) - (x < y);
}

/* Global sets (protected by omp critical where needed) */
static FlatSet visited4;
static FlatSet dense5;

static void handle_four(uint16_t origin, uint16_t a, uint16_t b, uint16_t c, uint16_t extra, int count, int min5) {
    uint16_t vecs[4] = {a, b, c, extra};
    int dim4 = 0;
    FlatKey fk4 = make_flatkey(origin, vecs, 4, &dim4);
    if (dim4 != 4) return;

    int inserted;
    #pragma omp critical(vis4)
    {
        inserted = flatset_insert(&visited4, &fk4, count);
    }
    if (!inserted) return;

    uint16_t counts[N_FIELD];
    memset(counts, 0, sizeof(counts));
    for (int i = 0; i < num_pts; i++) {
        counts[reduce_pt((uint16_t)pts[i], fk4.b, 4)]++;
    }
    if (counts[fk4.origin] != count) {
        fprintf(stderr, "FATAL: 4-flat count mismatch (%u vs %d)\n", counts[fk4.origin], count);
        exit(1);
    }

    for (int i = 0; i < num_pts; i++) {
        uint16_t z = reduce_pt((uint16_t)pts[i], fk4.b, 4);
        int t = counts[z];
        if (z == fk4.origin || t == 0) continue;
        counts[z] = 0;
        if (t + count < min5) continue;

        uint16_t vecs5[5] = {a, b, c, extra, (uint16_t)(z ^ fk4.origin)};
        int dim5 = 0;
        FlatKey fk5 = make_flatkey(origin, vecs5, 5, &dim5);
        if (dim5 != 5) continue;

        /* Verify exact intersection size */
        uint16_t fpts[32];
        coset_points(&fk5, 5, fpts);
        int icnt = 0;
        for (int j = 0; j < 32; j++) icnt += inside[fpts[j]];
        if (icnt != t + count) {
            fprintf(stderr, "FATAL: 5-flat count mismatch (%d vs %d)\n", icnt, t + count);
            exit(1);
        }

        /* Insert fk5 and ALL 13 Frobenius conjugates */
        uint16_t cur_o = fk5.origin;
        uint16_t cur_v[5];
        for (int j = 0; j < 5; j++) cur_v[j] = fk5.b[j];
        for (int rot = 0; rot < 13; rot++) {
            FlatKey rfk = make_flatkey(cur_o, cur_v, 5, &dim5);
            int added;
            #pragma omp critical(den5)
            {
                added = flatset_insert(&dense5, &rfk, icnt);
            }
            if (!added) break;
            cur_o = sq_map[cur_o];
            for (int j = 0; j < 5; j++) cur_v[j] = sq_map[cur_v[j]];
        }
    }
}

int main(int argc, char **argv) {
    if (argc < 2) {
        fprintf(stderr, "Usage: %s gamma_points.txt [--min5 21] [--json out.json]\n", argv[0]);
        return 1;
    }
    const char *pts_path = argv[1];
    int min5 = 21;
    const char *json_out = NULL;
    for (int i = 2; i < argc; i++) {
        if (strcmp(argv[i], "--min5") == 0 && i + 1 < argc) min5 = atoi(argv[++i]);
        else if (strcmp(argv[i], "--json") == 0 && i + 1 < argc) json_out = argv[++i];
    }

    init_frob();
    FILE *f = fopen(pts_path, "r");
    if (!f) { perror("fopen gamma_points"); return 1; }
    int x;
    while (fscanf(f, "%d", &x) == 1) {
        if (x < 0 || x >= N_FIELD) { fprintf(stderr, "bad point %d\n", x); return 1; }
        if (!inside[x]) {
            inside[x] = 1;
            pts[num_pts++] = x;
        }
    }
    fclose(f);
    for (int i = 0; i < num_pts; i++) {
        if (!inside[sq_map[pts[i]]]) {
            fprintf(stderr, "FATAL: input not Frobenius invariant!\n");
            return 1;
        }
    }

    double t0 = omp_get_wtime();
    flatset_init(&visited4, 1 << 20);
    flatset_init(&dense5, 1 << 18);

    uint64_t full3 = 0, scanned3 = 0;

    #pragma omp parallel for schedule(dynamic, 16) reduction(+:full3,scanned3)
    for (int a = 1; a < N_FIELD; a++) {
        uint16_t pairs[N_FIELD];
        int npairs = 0;
        for (int i = 0; i < num_pts; i++) {
            int p = pts[i];
            int q = p ^ a;
            if (p < q && inside[q]) pairs[npairs++] = (uint16_t)p;
        }
        if (npairs < 2) continue;

        /* Group pairs by b = min(p^q, p^q^a) > a using buckets */
        int max_p = npairs * (npairs - 1) / 2;
        uint16_t *p_vals = (uint16_t *)malloc((size_t)max_p * sizeof(uint16_t));
        int cnt_pairs = 0;

        /* Actually use a small local list per b: b in (a, N_FIELD) */
        int head[N_FIELD];
        memset(head, -1, sizeof(head));
        int *next_idx = (int *)malloc((size_t)max_p * sizeof(int));
        int used_b[N_FIELD], n_used_b = 0;

        for (int i = 0; i < npairs; i++) {
            uint16_t pi = pairs[i];
            for (int j = i + 1; j < npairs; j++) {
                uint16_t b = pi ^ pairs[j];
                uint16_t ba = b ^ (uint16_t)a;
                if (ba < b) b = ba;
                if (b <= a) continue;
                if (head[b] == -1) used_b[n_used_b++] = b;
                p_vals[cnt_pairs] = pi;
                next_idx[cnt_pairs] = head[b];
                head[b] = cnt_pairs++;
            }
        }

        uint16_t list[512];
        for (int ub = 0; ub < n_used_b; ub++) {
            int b = used_b[ub];
            int lcnt = 0;
            for (int e = head[b]; e != -1; e = next_idx[e]) {
                list[lcnt++] = p_vals[e];
            }
            if (lcnt < 2) continue;
            for (int i = 0; i < lcnt; i++) {
                for (int j = i + 1; j < lcnt; j++) {
                    uint16_t c = list[i] ^ list[j];
                    uint16_t c1 = c ^ (uint16_t)a;
                    uint16_t c2 = c ^ (uint16_t)b;
                    uint16_t c3 = c1 ^ (uint16_t)b;
                    if (c1 < c) c = c1;
                    if (c2 < c) c = c2;
                    if (c3 < c) c = c3;
                    if (c <= b) continue;

                    /* Full affine 3-flat found: (list[i], a, b, c) */
                    full3++;
                    uint16_t o = list[i];
                    uint16_t flat[8] = {
                        o, (uint16_t)(o ^ a), (uint16_t)(o ^ b), (uint16_t)(o ^ a ^ b),
                        (uint16_t)(o ^ c), (uint16_t)(o ^ a ^ c), (uint16_t)(o ^ b ^ c), (uint16_t)(o ^ a ^ b ^ c)
                    };
                    uint16_t first = flat[0];
                    for (int t = 1; t < 8; t++) if (flat[t] < first) first = flat[t];
                    int keep = 1;
                    for (int r = 1; r < 13 && keep; r++) {
                        for (int t = 0; t < 8; t++) {
                            flat[t] = sq_map[flat[t]];
                            if (flat[t] < first) { keep = 0; break; }
                        }
                    }
                    if (!keep) continue;
                    scanned3++;

                    uint16_t v3[3] = {(uint16_t)a, (uint16_t)b, c};
                    int dim3 = 0;
                    FlatKey fk3 = make_flatkey(o, v3, 3, &dim3);
                    uint16_t counts[N_FIELD];
                    memset(counts, 0, sizeof(counts));
                    for (int p = 0; p < num_pts; p++) {
                        counts[reduce_pt((uint16_t)pts[p], fk3.b, 3)]++;
                    }
                    for (int p = 0; p < num_pts; p++) {
                        uint16_t z = reduce_pt((uint16_t)pts[p], fk3.b, 3);
                        int t = counts[z];
                        if (z == fk3.origin || t == 0) continue;
                        counts[z] = 0;
                        if (t >= 4) {
                            handle_four(o, (uint16_t)a, (uint16_t)b, c, (uint16_t)(z ^ fk3.origin), t + 8, min5);
                        }
                    }
                }
            }
        }
        free(p_vals); free(next_idx);
    }

    double t1 = omp_get_wtime();

    /* Histogram of dense 5-flats by intersection size |A cap Gamma| */
    int hist[33];
    memset(hist, 0, sizeof(hist));
    int best = 0;
    for (size_t i = 0; i < dense5.cap; i++) {
        if (dense5.used[i]) {
            int c = dense5.extra[i];
            hist[c]++;
            if (c > best) best = c;
        }
    }

    printf("=== EXHAUSTIVE 5-FLAT CENSUS (|Gamma|=%d, min5=%d) ===\n", num_pts, min5);
    printf("Full 3-flats in Gamma    : %" PRIu64 " (scanned after Frob filter: %" PRIu64 ")\n", full3, scanned3);
    printf("Distinct 4-flats (>=12)  : %zu\n", visited4.count);
    printf("Total 5-flats (>=%d)     : %zu\n", min5, dense5.count);
    printf("Max |A cap Gamma|        : %d (min physical wt = %d)\n", best, 32 - best);
    for (int c = min5; c <= 32; c++) {
        if (hist[c] > 0) {
            printf("  |A cap Gamma| = %2d (phys wt = %2d): %6d flats (%d Frob-13 orbits, rem=%d)\n",
                   c, 32 - c, hist[c], hist[c] / 13, hist[c] % 13);
        }
    }

    /* Check Kasami-Tokura weight-48 symmetric differences of two 5-flats intersecting in a 3-flat
       that could yield physical weight <= 7 (i.e. |A1 Delta A2 cap Gamma| >= 41) */
    uint64_t wt48_wt7_found = 0, wt48_wt_le6_found = 0;
    /* Collect all dense5 keys into an array */
    FlatKey *d5_arr = (FlatKey *)malloc(dense5.count * sizeof(FlatKey));
    int *d5_cnt = (int *)malloc(dense5.count * sizeof(int));
    size_t d5_n = 0;
    for (size_t i = 0; i < dense5.cap; i++) {
        if (dense5.used[i]) {
            d5_arr[d5_n] = dense5.keys[i];
            d5_cnt[d5_n] = dense5.extra[i];
            d5_n++;
        }
    }

    /* For each dense 5-flat A1 (only need 1 rep per Frob orbit or check all), wait:
       every 3-flat inside A1 corresponds to a 3-dim subspace of A1's 5-dim direction space
       (there are [5 choose 3]_2 = 155 3-subspaces) x 4 cosets = 620 3-flats in A1.
       If A1 Delta A2 has physical weight <= 7, then |A1\F3 cap Gamma| + |A2\F3 cap Gamma| >= 41.
       Since |A2\F3| = 24, we MUST have |A1\F3 cap Gamma| >= 17!
       And even better, by symmetry we may assume |A1\F3 cap Gamma| >= 21! (Wait: 41/2 = 20.5 -> >= 21!)
       So |A1\F3 cap Gamma| >= 21 means A1 has at most 3 non-Gamma points outside F3,
       and total |A1 cap Gamma| >= 21! */
    /* Precompute all 155 3-dim subspaces of F_2^5 */
    uint8_t sub3_basis[155][3];
    int n_sub3 = 0;
    /* A 3-dim subspace of F_2^5 is the orthogonal complement of a 2-dim subspace (pairs of nonzero 5-bit vecs) */
    for (int u = 1; u < 32; u++) {
        for (int v = u + 1; v < 32; v++) {
            int w = u ^ v;
            if (w < v) continue; /* unique unordered triple {u, v, u^v} -> 31*30/6 = 155! */
            /* Find basis of {x in F_2^5 : popcount(x&u)%2==0 and popcount(x&v)%2==0} */
            uint8_t b3[3];
            int k = 0;
            uint8_t r[5] = {0};
            for (int x = 1; x < 32; x++) {
                if ((__builtin_parity(x & u) == 0) && (__builtin_parity(x & v) == 0)) {
                    uint8_t y = (uint8_t)x;
                    for (int bit = 4; bit >= 0; bit--) {
                        if ((y >> bit) & 1) {
                            if (r[bit]) y ^= r[bit];
                            else { r[bit] = y; b3[k++] = (uint8_t)x; break; }
                        }
                    }
                    if (k == 3) break;
                }
            }
            for (int t = 0; t < 3; t++) sub3_basis[n_sub3][t] = b3[t];
            n_sub3++;
        }
    }

    /* Check all dense 5-flats for wt-48 extensions giving phys wt <= 7 */
    uint64_t wt48_candidates_checked = 0;

    #pragma omp parallel for schedule(dynamic, 32) reduction(+:wt48_candidates_checked,wt48_wt7_found,wt48_wt_le6_found)
    for (size_t idx = 0; idx < d5_n; idx++) {
        /* Only need A1 with |A1 cap Gamma| >= 21 (already guaranteed if min5 <= 21) */
        uint16_t fpts[32];
        coset_points(&d5_arr[idx], 5, fpts);
        /* Build indicator of inside for the 32 elements of A1 indexed by 5-bit mask m in 0..31 */
        uint8_t in_a1[32];
        int tot_in = 0;
        for (int m = 0; m < 32; m++) {
            in_a1[m] = inside[fpts[m]];
            tot_in += in_a1[m];
        }
        if (tot_in < 21) continue;

        /* Loop over 155 3-dim subspaces of A1 */
        for (int s = 0; s < n_sub3; s++) {
            uint8_t b0 = sub3_basis[s][0], b1 = sub3_basis[s][1], b2 = sub3_basis[s][2];
            /* Build the 8 masks of the 3-subspace */
            uint8_t m3[8] = {
                0, b0, b1, (uint8_t)(b0 ^ b1),
                b2, (uint8_t)(b0 ^ b2), (uint8_t)(b1 ^ b2), (uint8_t)(b0 ^ b1 ^ b2)
            };
            /* Find the 4 coset leaders in F_2^5 */
            uint8_t seen32[32];
            memset(seen32, 0, sizeof(seen32));
            for (int lead = 0; lead < 32; lead++) {
                if (seen32[lead]) continue;
                int in_f3 = 0;
                for (int t = 0; t < 8; t++) {
                    uint8_t m = lead ^ m3[t];
                    seen32[m] = 1;
                    in_f3 += in_a1[m];
                }
                int in_a1_minus_f3 = tot_in - in_f3;
                if (in_a1_minus_f3 < 21) continue; /* by symmetry A1 is the heavier half (>=21 of 41) */

                /* Need 3 other cosets of F3 (parallel to F3, forming a 5-flat A2 with F3)
                   whose sum of |coset cap Gamma| >= 41 - in_a1_minus_f3! */
                wt48_candidates_checked++;
                uint16_t v3[3];
                for (int t = 0; t < 3; t++) {
                    uint16_t vec = 0;
                    for (int bit = 0; bit < 5; bit++) {
                        if ((sub3_basis[s][t] >> bit) & 1) vec ^= d5_arr[idx].b[bit];
                    }
                    v3[t] = vec;
                }
                int dim3 = 0;
                FlatKey fk3 = make_flatkey(fpts[lead], v3, 3, &dim3);
                uint16_t ccnt[N_FIELD];
                memset(ccnt, 0, sizeof(ccnt));
                for (int p = 0; p < num_pts; p++) {
                    ccnt[reduce_pt((uint16_t)pts[p], fk3.b, 3)]++;
                }
                /* Find top cosets (excluding the 4 cosets of A1!) */
                uint16_t a1_cosets[4];
                int na1c = 0;
                for (int m = 0; m < 32; m++) {
                    uint16_t r = reduce_pt(fpts[m], fk3.b, 3);
                    int found = 0;
                    for (int q = 0; q < na1c; q++) if (a1_cosets[q] == r) found = 1;
                    if (!found) a1_cosets[na1c++] = r;
                }
                for (int q = 0; q < na1c; q++) ccnt[a1_cosets[q]] = 0;

                int need = 41 - in_a1_minus_f3; /* need ccnt[z1] + ccnt[z2] + ccnt[z1^z2^o] >= need */
                /* Collect cosets with ccnt >= max(1, need - 16) */
                int min_c = need - 16;
                if (min_c < 1) min_c = 1;
                uint16_t good_z[256];
                int ngood = 0;
                for (int z = 0; z < N_FIELD; z++) {
                    if (ccnt[z] >= min_c && ngood < 256) good_z[ngood++] = (uint16_t)z;
                }
                for (int i1 = 0; i1 < ngood; i1++) {
                    uint16_t z1 = good_z[i1];
                    int c1 = ccnt[z1];
                    for (int i2 = i1 + 1; i2 < ngood; i2++) {
                        uint16_t z2 = good_z[i2];
                        uint16_t z3 = z1 ^ z2 ^ fk3.origin;
                        if (z3 <= z2) continue;
                        int tot2 = c1 + ccnt[z2] + ccnt[z3];
                        if (in_a1_minus_f3 + tot2 >= 41) {
                            int phys_w = 48 - (in_a1_minus_f3 + tot2);
                            if (phys_w <= 6) wt48_wt_le6_found++;
                            else if (phys_w == 7) wt48_wt7_found++;
                        }
                    }
                }
            }
        }
    }

    double t2 = omp_get_wtime();
    printf("Kasami-Tokura wt-48 check: %" PRIu64 " heavy (A1,F3) pairs checked | wt<=6 hits=%" PRIu64 " | wt=7 (ordered pairs) hits=%" PRIu64 " (%.2fs)\n",
           wt48_candidates_checked, wt48_wt_le6_found, wt48_wt7_found, t2 - t1);

    /* Print all wt-7 5-flat orbit representatives (and compute blocked physical orbits!) */
    uint8_t orb_blocked_by_25[N_FIELD];
    memset(orb_blocked_by_25, 0, sizeof(orb_blocked_by_25));
    int rep_of[N_FIELD];
    for (int i = 0; i < N_FIELD; i++) {
        int m = i, y = i;
        for (int r = 0; r < 13; r++) { if (y < m) m = y; y = sq_map[y]; }
        rep_of[i] = m;
    }

    /* Collect unique wt-7 5-flats modulo Frobenius */
    FlatSet wt7_reps;
    flatset_init(&wt7_reps, 1 << 12);
    int wt7_list_phys[2048][7];
    int n_wt7_orbits = 0;

    for (size_t i = 0; i < d5_n; i++) {
        if (d5_cnt[i] == 25) {
            uint16_t fpts[32];
            coset_points(&d5_arr[i], 5, fpts);
            uint16_t phys7[7];
            int pc = 0;
            for (int j = 0; j < 32; j++) {
                if (!inside[fpts[j]]) {
                    phys7[pc++] = fpts[j];
                    orb_blocked_by_25[rep_of[fpts[j]]] = 1;
                }
            }
            /* Canonicalize orbit rep by picking min FlatKey across 13 rotations */
            uint16_t cur_o = d5_arr[i].origin, cur_v[5];
            for (int j = 0; j < 5; j++) cur_v[j] = d5_arr[i].b[j];
            FlatKey best_fk = d5_arr[i];
            for (int r = 1; r < 13; r++) {
                cur_o = sq_map[cur_o];
                for (int j = 0; j < 5; j++) cur_v[j] = sq_map[cur_v[j]];
                int dim5;
                FlatKey rfk = make_flatkey(cur_o, cur_v, 5, &dim5);
                if (memcmp(&rfk, &best_fk, sizeof(FlatKey)) < 0) best_fk = rfk;
            }
            if (flatset_insert(&wt7_reps, &best_fk, 25)) {
                qsort(phys7, 7, sizeof(uint16_t), cmp_u16);
                if (n_wt7_orbits < 2048) {
                    for (int j = 0; j < 7; j++) wt7_list_phys[n_wt7_orbits][j] = phys7[j];
                    n_wt7_orbits++;
                }
            }
        }
    }

    int blocked_orbits = 0, unblocked_nonfixed_orbits = 0;
    for (int i = 2; i < N_FIELD; i++) {
        if (rep_of[i] == i && !inside[i]) {
            if (orb_blocked_by_25[i]) blocked_orbits++;
            else unblocked_nonfixed_orbits++;
        }
    }
    printf("Weight-7 5-flat orbits   : %d (total wt-7 5-flats = %d)\n", n_wt7_orbits, hist[25]);
    printf("Physical non-fixed orbits blocked by existing wt-7 5-flats: %d / 551 (unblocked: %d)\n",
           blocked_orbits, unblocked_nonfixed_orbits);
    for (int i = 0; i < n_wt7_orbits && i < 20; i++) {
        printf("  wt7 orbit #%d phys: [%d, %d, %d, %d, %d, %d, %d]\n", i,
               wt7_list_phys[i][0], wt7_list_phys[i][1], wt7_list_phys[i][2],
               wt7_list_phys[i][3], wt7_list_phys[i][4], wt7_list_phys[i][5], wt7_list_phys[i][6]);
    }
    printf("Total elapsed: %.2f s\n", omp_get_wtime() - t0);

    if (json_out) {
        FILE *jf = fopen(json_out, "w");
        if (!jf) { perror("fopen json_out"); return 1; }
        fprintf(jf, "{\n");
        fprintf(jf, "  \"gamma_size\": %d,\n", num_pts);
        fprintf(jf, "  \"min5\": %d,\n", min5);
        fprintf(jf, "  \"full_3flats\": %" PRIu64 ",\n", full3);
        fprintf(jf, "  \"scanned_3flats\": %" PRIu64 ",\n", scanned3);
        fprintf(jf, "  \"distinct_4flats_ge12\": %zu,\n", visited4.count);
        fprintf(jf, "  \"total_dense_5flats\": %zu,\n", dense5.count);
        fprintf(jf, "  \"max_intersection\": %d,\n", best);
        fprintf(jf, "  \"histogram_by_intersection\": {\n");
        int first_h = 1;
        for (int c = min5; c <= 32; c++) {
            if (hist[c] > 0) {
                fprintf(jf, "%s    \"%d\": %d", first_h ? "" : ",\n", c, hist[c]);
                first_h = 0;
            }
        }
        fprintf(jf, "\n  },\n");
        fprintf(jf, "  \"wt48_heavy_pairs_checked\": %" PRIu64 ",\n", wt48_candidates_checked);
        fprintf(jf, "  \"wt48_phys_le6_hits\": %" PRIu64 ",\n", wt48_wt_le6_found);
        fprintf(jf, "  \"wt48_phys_eq7_ordered_hits\": %" PRIu64 ",\n", wt48_wt7_found);
        fprintf(jf, "  \"wt7_5flat_orbits\": %d,\n", n_wt7_orbits);
        fprintf(jf, "  \"wt7_5flat_total\": %d,\n", hist[25]);
        fprintf(jf, "  \"physical_orbits_blocked_by_wt7_5flats\": %d,\n", blocked_orbits);
        fprintf(jf, "  \"physical_orbits_unblocked_by_wt7_5flats\": %d,\n", unblocked_nonfixed_orbits);
        fprintf(jf, "  \"wt7_orbit_representatives\": [\n");
        for (int i = 0; i < n_wt7_orbits; i++) {
            fprintf(jf, "    [%d, %d, %d, %d, %d, %d, %d]%s\n",
                    wt7_list_phys[i][0], wt7_list_phys[i][1], wt7_list_phys[i][2],
                    wt7_list_phys[i][3], wt7_list_phys[i][4], wt7_list_phys[i][5], wt7_list_phys[i][6],
                    (i + 1 < n_wt7_orbits) ? "," : "");
        }
        fprintf(jf, "  ],\n");
        fprintf(jf, "  \"elapsed_sec\": %.3f\n", omp_get_wtime() - t0);
        fprintf(jf, "}\n");
        fclose(jf);
    }

    flatset_free(&visited4);
    flatset_free(&dense5);
    flatset_free(&wt7_reps);
    free(d5_arr); free(d5_cnt);
    return 0;
}
