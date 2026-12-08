/* mitm_f8.c -- Exact minimum-weight syndrome solver over F_8 up to weight 6
 * via normalized syndrome hashing + hash-partitioned 3+3 meet-in-the-middle.
 *
 * Input (stdin):
 *   n r k WMAX
 *   r rows of n ints in 0..7 (G0)
 *   k rows of n ints in 0..7 (G1; k=0 means find min nonzero weight of G0^perp)
 *
 * Output (stdout):
 *   If found with weight w <= WMAX:
 *     "FOUND w"
 *     w pairs "idx val" (sorted)
 *   Else:
 *     "NONE_UP_TO WMAX"
 *   (Meaning d_Z >= WMAX + 1 is 100% mathematically certified!)
 */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>

static uint8_t MUL[8][8], INV[8];
static int n, r, kk, WMAX;

/* Syndrome vector over F_8^r packed as 3 bits per coord -> up to r <= 85 (4 uint64_t = 256 bits) */
typedef struct { uint64_t w[4]; } syn_t;
static int nwords;

static syn_t *C0; /* n columns of G0 */
static uint8_t *G1_col; /* n * kk (column-major) */

static inline uint8_t gmul(uint8_t a, uint8_t b) {
    uint8_t res = 0;
    for (int i = 0; i < 3; i++) if ((b >> i) & 1) res ^= (uint8_t)(a << i);
    for (int i = 4; i >= 3; i--) if ((res >> i) & 1) res ^= (uint8_t)(0xB << (i - 3));
    return res;
}

static inline int syn_is_zero(const syn_t *s) {
    uint64_t acc = 0;
    for (int i = 0; i < nwords; i++) acc |= s->w[i];
    return acc == 0;
}

static inline int syn_eq(const syn_t *a, const syn_t *b) {
    for (int i = 0; i < nwords; i++) if (a->w[i] != b->w[i]) return 0;
    return 1;
}

static inline syn_t syn_xor(const syn_t *a, const syn_t *b) {
    syn_t c;
    for (int i = 0; i < nwords; i++) c.w[i] = a->w[i] ^ b->w[i];
    return c;
}

/* Precompute scalar-multiplied columns C0_mul[a][col] for a = 0..7 */
static syn_t *C0_mul[8];

/* Multiply an arbitrary syndrome s by scalar a in 1..7.
 * Each 3-bit slot (coord j) is stored at bits (3*j, 3*j+1, 3*j+2) inside w[j/21] (21 coords = 63 bits per word!).
 */
static uint64_t M0_MASK = 0, M1_MASK = 0, M2_MASK = 0;
static inline void syn_set(syn_t *s, int j, uint8_t val) {
    int wi = j / 21;
    int bi = (j % 21) * 3;
    s->w[wi] |= ((uint64_t)val) << bi;
}

static inline uint8_t syn_get(const syn_t *s, int j) {
    int wi = j / 21;
    int bi = (j % 21) * 3;
    return (uint8_t)((s->w[wi] >> bi) & 7ULL);
}

/* Fast SWAR multiplication of 21 F_8 coords in a single uint64_t by scalar a in 1..7! */
static inline uint64_t swar_mul_word(uint64_t x, uint8_t a) {
    uint64_t b0 = x & M0_MASK;          /* coeff of 1 at bit 0 of each 3-bit slot */
    uint64_t b1 = (x >> 1) & M0_MASK;   /* coeff of alpha */
    uint64_t b2 = (x >> 2) & M0_MASK;   /* coeff of alpha^2 */
    /* Compute a * (b0 + b1*a + b2*a^2) using precomputed bit-linear combinations */
    uint64_t r0 = 0, r1 = 0, r2 = 0;
    uint8_t m0 = MUL[a][1], m1 = MUL[a][2], m2 = MUL[a][4];
    if (m0 & 1) r0 ^= b0;
    if (m0 & 2) r1 ^= b0;
    if (m0 & 4) r2 ^= b0;
    if (m1 & 1) r0 ^= b1;
    if (m1 & 2) r1 ^= b1;
    if (m1 & 4) r2 ^= b1;
    if (m2 & 1) r0 ^= b2;
    if (m2 & 2) r1 ^= b2;
    if (m2 & 4) r2 ^= b2;
    return r0 | (r1 << 1) | (r2 << 2);
}

/* Normalize nonzero syndrome s so its first nonzero F_8 coordinate is 1.
 * Returns multiplier m in 1..7 such that m * s is normalized, and writes normalized into *out.
 */
static inline uint8_t syn_norm(const syn_t *s, syn_t *out) {
    uint8_t first = 0;
    for (int wi = 0; wi < nwords; wi++) {
        if (s->w[wi]) {
            int tz = __builtin_ctzll(s->w[wi]);
            int slot = tz / 3;
            first = (uint8_t)((s->w[wi] >> (slot * 3)) & 7ULL);
            break;
        }
    }
    uint8_t m = INV[first];
    if (m == 1) {
        *out = *s;
    } else {
        for (int wi = 0; wi < nwords; wi++) out->w[wi] = swar_mul_word(s->w[wi], m);
    }
    return m;
}

static inline uint64_t syn_hash(const syn_t *s) {
    uint64_t h = 0x9e3779b97f4a7c15ULL;
    for (int i = 0; i < nwords; i++) {
        uint64_t x = s->w[i];
        x ^= x >> 30;
        x *= 0xbf58476d1ce4e5b9ULL;
        x ^= x >> 27;
        x *= 0x94d049bb133111ebULL;
        x ^= x >> 31;
        h ^= x + 0x9e3779b97f4a7c15ULL + (h << 6) + (h >> 2);
    }
    return h;
}

/* Check whether candidate word (idx[0..w-1], val[0..w-1]) has G0 z^T = 0 AND (kk==0 or G1 z^T != 0) */
static int check_word(int w, const int *idx, const uint8_t *val) {
    syn_t s; memset(&s, 0, sizeof s);
    for (int t = 0; t < w; t++) {
        const syn_t *c = &C0_mul[val[t]][idx[t]];
        for (int wi = 0; wi < nwords; wi++) s.w[wi] ^= c->w[wi];
    }
    if (!syn_is_zero(&s)) return 0;
    if (kk == 0) return 1;
    for (int row = 0; row < kk; row++) {
        uint8_t acc = 0;
        for (int t = 0; t < w; t++) acc ^= MUL[G1_col[idx[t] * kk + row]][val[t]];
        if (acc != 0) return 1;
    }
    return 0;
}

static void report_found(int w, const int *idx, const uint8_t *val) {
    printf("FOUND %d\n", w);
    for (int t = 0; t < w; t++) printf("%d %d%s", idx[t], (int)val[t], (t + 1 == w) ? "\n" : " ");
    exit(0);
}

/* Open-addressing chained hash table using head[] + next[] arrays for exact collision listing */
typedef struct {
    syn_t key;
    uint32_t payload;
    int32_t next;
} node_t;

typedef struct {
    int32_t *head;
    uint32_t mask;
    node_t *nodes;
    size_t count, cap;
} htab_t;

static void htab_init(htab_t *t, size_t max_entries) {
    size_t nb = 16;
    while (nb < max_entries * 2) nb <<= 1;
    t->mask = (uint32_t)(nb - 1);
    t->head = malloc(nb * sizeof(int32_t));
    memset(t->head, -1, nb * sizeof(int32_t));
    t->nodes = malloc(max_entries * sizeof(node_t));
    t->count = 0;
    t->cap = max_entries;
}

static void htab_clear(htab_t *t) {
    memset(t->head, -1, ((size_t)t->mask + 1) * sizeof(int32_t));
    t->count = 0;
}

static void htab_free(htab_t *t) {
    free(t->head);
    free(t->nodes);
}

static inline void htab_insert(htab_t *t, const syn_t *key, uint64_t h, uint32_t payload) {
    uint32_t b = (uint32_t)h & t->mask;
    int32_t id = (int32_t)t->count++;
    t->nodes[id].key = *key;
    t->nodes[id].payload = payload;
    t->nodes[id].next = t->head[b];
    t->head[b] = id;
}

/* Compact 64-bit-hash table for weight 6 (stores 64-bit hash + 32-bit payload; verifies exact syndrome on match!) */
typedef struct {
    uint64_t h;
    uint32_t payload;
    int32_t next;
} node6_t;

typedef struct {
    int32_t *head;
    uint32_t mask;
    node6_t *nodes;
    size_t count, cap;
} htab6_t;

static void htab6_init(htab6_t *t, size_t max_entries) {
    size_t nb = 16;
    while (nb < max_entries * 2) nb <<= 1;
    t->mask = (uint32_t)(nb - 1);
    t->head = malloc(nb * sizeof(int32_t));
    memset(t->head, -1, nb * sizeof(int32_t));
    t->nodes = malloc(max_entries * sizeof(node6_t));
    t->count = 0;
    t->cap = max_entries;
}

static void htab6_clear(htab6_t *t) {
    memset(t->head, -1, ((size_t)t->mask + 1) * sizeof(int32_t));
    t->count = 0;
}

static void htab6_free(htab6_t *t) {
    free(t->head);
    free(t->nodes);
}

static inline void htab6_insert(htab6_t *t, uint64_t h, uint32_t payload) {
    uint32_t b = (uint32_t)(h >> 16) & t->mask;
    int32_t id = (int32_t)t->count++;
    t->nodes[id].h = h;
    t->nodes[id].payload = payload;
    t->nodes[id].next = t->head[b];
    t->head[b] = id;
}

static inline uint32_t pack2(int i, int j, uint8_t a, uint8_t m) {
    /* i, j < 256; a, m in 1..7 */
    return ((uint32_t)i) | ((uint32_t)j << 8) | ((uint32_t)a << 16) | ((uint32_t)m << 20);
}

static inline uint32_t pack3(int i, int j, int l, uint8_t a, uint8_t b, uint8_t m) {
    /* Supports n <= 255: i,j,l in 0..255 (8 bits each? Wait: 24 + 9 = 33 bits!
     * For n <= 128: i,j,l in 0..127 (7 bits each = 21 bits) + a,b,m (3 bits each = 9 bits) = 30 bits! */
    return ((uint32_t)i) | ((uint32_t)j << 7) | ((uint32_t)l << 14) | ((uint32_t)a << 21) | ((uint32_t)b << 24) | ((uint32_t)m << 27);
}

int main(void) {
    for (int a = 0; a < 8; a++) for (int b = 0; b < 8; b++) MUL[a][b] = gmul((uint8_t)a, (uint8_t)b);
    for (int a = 1; a < 8; a++) for (int b = 1; b < 8; b++) if (MUL[a][b] == 1) INV[a] = (uint8_t)b;
    for (int slot = 0; slot < 21; slot++) M0_MASK |= 1ULL << (slot * 3);
    M1_MASK = M0_MASK << 1;
    M2_MASK = M0_MASK << 2;

    if (scanf("%d %d %d %d", &n, &r, &kk, &WMAX) != 4) return 1;
    if (r > 84) { fprintf(stderr, "r > 84 unsupported\n"); return 2; }
    nwords = (r + 20) / 21;
    if (nwords == 0) nwords = 1;

    C0 = calloc(n, sizeof(syn_t));
    for (int row = 0; row < r; row++) {
        for (int col = 0; col < n; col++) {
            int x; scanf("%d", &x);
            if (x) syn_set(&C0[col], row, (uint8_t)x);
        }
    }
    G1_col = calloc((size_t)n * (kk ? kk : 1), sizeof(uint8_t));
    for (int row = 0; row < kk; row++) {
        for (int col = 0; col < n; col++) {
            int x; scanf("%d", &x);
            G1_col[col * kk + row] = (uint8_t)x;
        }
    }
    for (int a = 0; a < 8; a++) {
        C0_mul[a] = calloc(n, sizeof(syn_t));
        if (a == 0) continue;
        for (int col = 0; col < n; col++) {
            for (int wi = 0; wi < nwords; wi++) C0_mul[a][col].w[wi] = swar_mul_word(C0[col].w[wi], (uint8_t)a);
        }
    }

    /* Weight 1 */
    if (WMAX >= 1) {
        for (int i = 0; i < n; i++) {
            int idx[1] = {i}; uint8_t val[1] = {1};
            if (check_word(1, idx, val)) report_found(1, idx, val);
        }
    }

    /* Build H1 of normalized nonzero columns */
    htab_t H1;
    htab_init(&H1, (size_t)n + 16);
    for (int i = 0; i < n; i++) {
        if (syn_is_zero(&C0[i])) continue;
        syn_t ns; uint8_t m = syn_norm(&C0[i], &ns);
        uint64_t h = syn_hash(&ns);
        /* Weight 2 check against existing entries */
        if (WMAX >= 2) {
            uint32_t b = (uint32_t)h & H1.mask;
            for (int32_t id = H1.head[b]; id != -1; id = H1.nodes[id].next) {
                if (syn_eq(&H1.nodes[id].key, &ns)) {
                    int p = H1.nodes[id].payload & 0xFFFF;
                    uint8_t mp = (uint8_t)(H1.nodes[id].payload >> 16);
                    int idx[2] = {p, i}; uint8_t val[2] = {mp, m};
                    if (check_word(2, idx, val)) report_found(2, idx, val);
                }
            }
        }
        htab_insert(&H1, &ns, h, ((uint32_t)i) | ((uint32_t)m << 16));
    }
    if (WMAX <= 2) { printf("NONE_UP_TO %d\n", WMAX); return 0; }

    /* Weight 3 */
    for (int i = 0; i < n; i++) {
        for (int j = i + 1; j < n; j++) {
            for (uint8_t a = 1; a <= 7; a++) {
                syn_t s = syn_xor(&C0[i], &C0_mul[a][j]);
                if (syn_is_zero(&s)) continue;
                syn_t ns; uint8_t m = syn_norm(&s, &ns);
                uint64_t h = syn_hash(&ns);
                uint32_t b = (uint32_t)h & H1.mask;
                for (int32_t id = H1.head[b]; id != -1; id = H1.nodes[id].next) {
                    if (syn_eq(&H1.nodes[id].key, &ns)) {
                        int l = H1.nodes[id].payload & 0xFFFF;
                        if (l <= j) continue;
                        uint8_t ml = (uint8_t)(H1.nodes[id].payload >> 16);
                        int idx[3] = {i, j, l};
                        uint8_t val[3] = {m, MUL[m][a], ml};
                        if (check_word(3, idx, val)) report_found(3, idx, val);
                    }
                }
            }
        }
    }
    if (WMAX <= 3) { printf("NONE_UP_TO %d\n", WMAX); return 0; }

    /* Build H2 of all normalized pairs (i < j, a in 1..7) */
    size_t max_pairs = 7ULL * (size_t)n * (n - 1) / 2 + 16;
    htab_t H2;
    htab_init(&H2, max_pairs);
    for (int i = 0; i < n; i++) {
        for (int j = i + 1; j < n; j++) {
            for (uint8_t a = 1; a <= 7; a++) {
                syn_t s = syn_xor(&C0[i], &C0_mul[a][j]);
                if (syn_is_zero(&s)) continue;
                syn_t ns; uint8_t m = syn_norm(&s, &ns);
                uint64_t h = syn_hash(&ns);
                htab_insert(&H2, &ns, h, pack2(i, j, a, m));
            }
        }
    }

    /* Weight 4: collide pairs in H2 with j < p */
    for (size_t id = 0; id < H2.count; id++) {
        uint32_t pay1 = H2.nodes[id].payload;
        int i1 = pay1 & 0xFF, j1 = (pay1 >> 8) & 0xFF;
        uint8_t a1 = (pay1 >> 16) & 7, m1 = (pay1 >> 20) & 7;
        for (int32_t id2 = H2.nodes[id].next; id2 != -1; id2 = H2.nodes[id2].next) {
            if (!syn_eq(&H2.nodes[id].key, &H2.nodes[id2].key)) continue;
            uint32_t pay2 = H2.nodes[id2].payload;
            int i2 = pay2 & 0xFF, j2 = (pay2 >> 8) & 0xFF;
            if (j1 < i2) {
                uint8_t a2 = (pay2 >> 16) & 7, m2 = (pay2 >> 20) & 7;
                int idx[4] = {i1, j1, i2, j2};
                uint8_t val[4] = {m1, MUL[m1][a1], m2, MUL[m2][a2]};
                if (check_word(4, idx, val)) report_found(4, idx, val);
            } else if (j2 < i1) {
                uint8_t a2 = (pay2 >> 16) & 7, m2 = (pay2 >> 20) & 7;
                int idx[4] = {i2, j2, i1, j1};
                uint8_t val[4] = {m2, MUL[m2][a2], m1, MUL[m1][a1]};
                if (check_word(4, idx, val)) report_found(4, idx, val);
            }
        }
    }
    if (WMAX <= 4) { printf("NONE_UP_TO %d\n", WMAX); return 0; }

    /* Weight 5: iterate triples (i < j < l, a, b in 1..7) and look up in H2 with l < p */
    for (int i = 0; i < n; i++) {
        for (int j = i + 1; j < n; j++) {
            for (uint8_t a = 1; a <= 7; a++) {
                syn_t sij = syn_xor(&C0[i], &C0_mul[a][j]);
                for (int l = j + 1; l < n; l++) {
                    for (uint8_t b = 1; b <= 7; b++) {
                        syn_t s = syn_xor(&sij, &C0_mul[b][l]);
                        if (syn_is_zero(&s)) continue;
                        syn_t ns; uint8_t m = syn_norm(&s, &ns);
                        uint64_t h = syn_hash(&ns);
                        uint32_t bkt = (uint32_t)h & H2.mask;
                        for (int32_t id = H2.head[bkt]; id != -1; id = H2.nodes[id].next) {
                            if (!syn_eq(&H2.nodes[id].key, &ns)) continue;
                            uint32_t pay = H2.nodes[id].payload;
                            int p = pay & 0xFF, q = (pay >> 8) & 0xFF;
                            if (l >= p) continue;
                            uint8_t d = (pay >> 16) & 7, mp = (pay >> 20) & 7;
                            int idx[5] = {i, j, l, p, q};
                            uint8_t val[5] = {m, MUL[m][a], MUL[m][b], mp, MUL[mp][d]};
                            if (check_word(5, idx, val)) report_found(5, idx, val);
                        }
                    }
                }
            }
        }
    }
    if (WMAX <= 5) { printf("NONE_UP_TO %d\n", WMAX); return 0; }

    /* Weight 6: hash-partitioned 3+3 MITM (supports n <= 128) */
    if (n > 128) { fprintf(stderr, "WMAX=6 requires n<=128\n"); return 3; }
    htab_free(&H1);
    htab_free(&H2);
    size_t total_triples = 49ULL * (size_t)n * (n - 1) * (n - 2) / 6;
    int n_passes = 1;
    while (total_triples / n_passes > 2500000ULL) n_passes <<= 1;
    uint64_t pass_mask = (uint64_t)(n_passes - 1);
    size_t cap6 = (total_triples / n_passes) + (total_triples / (n_passes * 4)) + 4096;
    htab6_t H3;
    htab6_init(&H3, cap6);

    for (int pass = 0; pass < n_passes; pass++) {
        htab6_clear(&H3);
        for (int i = 0; i < n; i++) {
            for (int j = i + 1; j < n; j++) {
                for (uint8_t a = 1; a <= 7; a++) {
                    syn_t sij = syn_xor(&C0[i], &C0_mul[a][j]);
                    for (int l = j + 1; l < n; l++) {
                        for (uint8_t b = 1; b <= 7; b++) {
                            syn_t s = syn_xor(&sij, &C0_mul[b][l]);
                            if (syn_is_zero(&s)) continue;
                            syn_t ns; uint8_t m = syn_norm(&s, &ns);
                            uint64_t h = syn_hash(&ns);
                            if ((h & pass_mask) != (uint64_t)pass) continue;
                            uint32_t bkt = (uint32_t)(h >> 16) & H3.mask;
                            for (int32_t id = H3.head[bkt]; id != -1; id = H3.nodes[id].next) {
                                if (H3.nodes[id].h != h) continue;
                                uint32_t p2 = H3.nodes[id].payload;
                                int i2 = p2 & 127, j2 = (p2 >> 7) & 127, l2 = (p2 >> 14) & 127;
                                if (l2 < i) {
                                    uint8_t a2 = (p2 >> 21) & 7, b2 = (p2 >> 24) & 7, m2 = (p2 >> 27) & 7;
                                    int idx[6] = {i2, j2, l2, i, j, l};
                                    uint8_t val[6] = {m2, MUL[m2][a2], MUL[m2][b2], m, MUL[m][a], MUL[m][b]};
                                    if (check_word(6, idx, val)) report_found(6, idx, val);
                                } else if (l < i2) {
                                    uint8_t a2 = (p2 >> 21) & 7, b2 = (p2 >> 24) & 7, m2 = (p2 >> 27) & 7;
                                    int idx[6] = {i, j, l, i2, j2, l2};
                                    uint8_t val[6] = {m, MUL[m][a], MUL[m][b], m2, MUL[m2][a2], MUL[m2][b2]};
                                    if (check_word(6, idx, val)) report_found(6, idx, val);
                                }
                            }
                            if (H3.count >= H3.cap) {
                                H3.cap *= 2;
                                H3.nodes = realloc(H3.nodes, H3.cap * sizeof(node6_t));
                            }
                            htab6_insert(&H3, h, pack3(i, j, l, a, b, m));
                        }
                    }
                }
            }
        }
    }
    htab6_free(&H3);
    printf("NONE_UP_TO 6\n");
    return 0;
}
