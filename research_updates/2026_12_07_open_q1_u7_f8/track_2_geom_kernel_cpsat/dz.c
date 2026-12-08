/* Exact qudit Z-distance  d_Z = min{ wt(z) : z in G0^perp \ G^perp }  over GF(4)/GF(8)/GF(2).
   Equivalently min |S| such that rank(G[:,S]) > rank(G0[:,S]).
   Exhaustive DFS over column subsets with incremental Gaussian elimination (iterative deepening).
   Input (stdin): q m k n wmax  then m rows of n ints (first k rows = G1 logical, then G0).
   Output: "dZ <w>" (or "dZ >wmax") and the witness support, plus count of minimal supports if requested.
*/
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static int q, m, k, n, wmax;
static unsigned char MUL[8][8], INV[8];
static unsigned char COL[128][64]; /* COL[j][row] ; rows ordered: G0 rows first (r of them), then G1 rows */
static int r;
static unsigned char B[16][64][64]; /* basis per depth: B[depth][idx][row] */
static int PIV[16][64];
static int NB[16];
static int stackS[16];
static long long found_count = 0;
static int found = 0, count_all = 0;
static int bestS[16];

static void build_field(void) {
    int poly = (q == 8) ? 0xB : (q == 4 ? 0x7 : 0x3);
    int ex[16], lg[8];
    int x = 1;
    for (int i = 0; i < q - 1; i++) { ex[i] = x; lg[x] = i; x <<= 1; if (x & q) x ^= poly; }
    for (int a = 0; a < q; a++) for (int b = 0; b < q; b++)
        MUL[a][b] = (a && b) ? ex[(lg[a] + lg[b]) % (q - 1)] : 0;
    INV[0] = 0;
    for (int a = 1; a < q; a++) INV[a] = ex[(q - 1 - lg[a]) % (q - 1)];
}

static void dfs(int depth, int start, int w) {
    /* depth = number of columns chosen so far; basis at B[depth] */
    for (int j = start; j <= n - (w - depth); j++) {
        unsigned char v[64];
        memcpy(v, COL[j], m);
        int nb = NB[depth];
        for (int t = 0; t < nb; t++) {
            unsigned char c = v[PIV[depth][t]];
            if (c) { unsigned char *b = B[depth][t]; for (int i = 0; i < m; i++) v[i] ^= MUL[c][b[i]]; }
        }
        int p = -1;
        for (int i = 0; i < r; i++) if (v[i]) { p = i; break; }
        stackS[depth] = j;
        if (p < 0) {
            int nz = 0;
            for (int i = r; i < m; i++) if (v[i]) { nz = 1; break; }
            if (nz) {
                /* rank(G_S) > rank(G0_S) with |S| = depth+1 */
                if (depth + 1 == w) {
                    found_count++;
                    if (!found) { found = 1; memcpy(bestS, stackS, sizeof(int) * w); }
                    if (!count_all) return;
                }
                continue; /* any superset also qualifies but is not minimal at this w */
            }
        }
        if (depth + 1 == w) continue;
        /* new basis */
        int d2 = depth + 1;
        memcpy(B[d2], B[depth], sizeof(unsigned char) * 64 * nb);
        memcpy(PIV[d2], PIV[depth], sizeof(int) * nb);
        NB[d2] = nb;
        if (p >= 0) {
            unsigned char ic = INV[v[p]];
            for (int i = 0; i < m; i++) v[i] = MUL[ic][v[i]];
            memcpy(B[d2][nb], v, m);
            PIV[d2][nb] = p;
            NB[d2] = nb + 1;
        }
        dfs(d2, j + 1, w);
        if (found && !count_all) return;
    }
}

int main(int argc, char **argv) {
    if (argc > 1 && !strcmp(argv[1], "-c")) count_all = 1;
    if (scanf("%d %d %d %d %d", &q, &m, &k, &n, &wmax) != 5) return 1;
    build_field();
    r = m - k;
    static int G[64][128];
    for (int i = 0; i < m; i++) for (int j = 0; j < n; j++) scanf("%d", &G[i][j]);
    for (int j = 0; j < n; j++) {
        for (int i = 0; i < r; i++) COL[j][i] = (unsigned char)G[k + i][j];
        for (int i = 0; i < k; i++) COL[j][r + i] = (unsigned char)G[i][j];
    }
    for (int w = 1; w <= wmax; w++) {
        NB[0] = 0; found = 0; found_count = 0;
        dfs(0, 0, w);
        if (found) {
            printf("dZ %d\n", w);
            printf("support");
            for (int i = 0; i < w; i++) printf(" %d", bestS[i]);
            printf("\n");
            if (count_all) printf("count_min_supports %lld\n", found_count);
            return 0;
        }
    }
    printf("dZ >%d\n", wmax);
    return 0;
}
