/* bz_f8.c -- exact minimum weight of D \ E over F_8 (Brouwer-Zimmermann).
 *
 * D = row space of a K x n matrix over F_8 (F_8 = F_2[a]/(a^3+a+1), ints 0..7, bit i = coeff of a^i).
 * E = { z in D : H z^T = 0 } where H is k x n (k may be 0 => E = {0}).
 * Computes d = min { wt(z) : z in D, H z^T != 0 }   (or min nonzero weight if k == 0).
 *
 * Input (stdin):  n K k T PMAX
 *                 K rows of n ints (generator of D)
 *                 k rows of n ints (H)
 * T    : early-abort target: stop as soon as a word of weight < T is found (T=0 disables).
 * PMAX : maximum enumeration depth (0 = unlimited).
 * Output: "U L STATUS" then witness vector (n ints) if U finite.
 *   STATUS = EXACT (L>=U, d=U), BELOW_T (found U<T), CAPPED (d in [L,U]).
 */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>

#define MAXW 8          /* up to 512 coordinates */
#define MAXK 512
#define MAXINFO 64

static int MUL[8][8];
static int n, K, kk, T, PMAX, nw;

typedef struct { uint64_t p[3][MAXW]; } vec;
typedef struct { uint64_t s[3]; } syn;   /* k <= 64 */

static int gmul(int a, int b) {
    int r = 0;
    for (int i = 0; i < 3; i++) if (b >> i & 1) r ^= a << i;
    for (int i = 4; i >= 3; i--) if (r >> i & 1) r ^= 0xB << (i - 3);
    return r;
}

static unsigned char *D, *H;
static int ninfo;
static int rnk[MAXINFO];
static vec *R;      /* R[(j*K+i)*8+l] */
static syn *S;
static long long U = 1LL << 40;
static unsigned char wit[MAXW * 64];
static int stopflag = 0;

static void pack(const unsigned char *x, vec *v) {
    memset(v, 0, sizeof(vec));
    for (int t = 0; t < n; t++)
        for (int b = 0; b < 3; b++)
            if (x[t] >> b & 1) v->p[b][t >> 6] |= 1ULL << (t & 63);
}

static int popw(const vec *v) {
    int w = 0;
    for (int q = 0; q < nw; q++) w += __builtin_popcountll(v->p[0][q] | v->p[1][q] | v->p[2][q]);
    return w;
}

static void unpack(const vec *v, unsigned char *x) {
    for (int t = 0; t < n; t++) {
        int e = 0;
        for (int b = 0; b < 3; b++) if (v->p[b][t >> 6] >> (t & 63) & 1) e |= 1 << b;
        x[t] = (unsigned char)e;
    }
}

static int curj, curp;
static void dfs(int start, int depth, vec *acc, syn *sacc) {
    if (stopflag) return;
    for (int i = start; i < K; i++) {
        int lmax = (depth == 0) ? 1 : 7;
        for (int l = 1; l <= lmax; l++) {
            vec v; syn s;
            const vec *r = &R[((size_t)curj * K + i) * 8 + l];
            const syn *rs = &S[((size_t)curj * K + i) * 8 + l];
            for (int b = 0; b < 3; b++) for (int q = 0; q < nw; q++) v.p[b][q] = acc->p[b][q] ^ r->p[b][q];
            for (int b = 0; b < 3; b++) s.s[b] = sacc->s[b] ^ rs->s[b];
            if (depth + 1 == curp) {
                int ok = (kk == 0) ? 1 : ((s.s[0] | s.s[1] | s.s[2]) != 0);
                if (ok) {
                    int w = popw(&v);
                    if (w > 0 && w < U) {
                        U = w; unpack(&v, wit);
                        if (T > 0 && U < T) { stopflag = 1; return; }
                    }
                }
            } else {
                dfs(i + 1, depth + 1, &v, &s);
                if (stopflag) return;
            }
        }
    }
}

int main(void) {
    for (int a = 0; a < 8; a++) for (int b = 0; b < 8; b++) MUL[a][b] = gmul(a, b);
    if (scanf("%d %d %d %d %d", &n, &K, &kk, &T, &PMAX) != 5) return 1;
    nw = (n + 63) / 64;
    D = malloc((size_t)K * n + 1); H = malloc((size_t)kk * n + 1);
    for (int i = 0; i < K * n; i++) { int x; scanf("%d", &x); D[i] = (unsigned char)x; }
    for (int i = 0; i < kk * n; i++) { int x; scanf("%d", &x); H[i] = (unsigned char)x; }
    if (K == 0) { printf("INF 0 EXACT\n"); return 0; }
    int INV[8]; for (int a = 1; a < 8; a++) for (int b = 1; b < 8; b++) if (MUL[a][b] == 1) INV[a] = b;

    /* information sets */
    int *used = calloc(n, sizeof(int));
    unsigned char *G = malloc((size_t)MAXINFO * K * n);
    unsigned char *M = malloc((size_t)K * n);
    ninfo = 0;
    while (ninfo < MAXINFO) {
        memcpy(M, D, (size_t)K * n);
        int *isp = calloc(n, sizeof(int));
        int newp = 0, ok = 1;
        for (int i = 0; i < K; i++) {
            int pc = -1, pr = -1;
            for (int pass = 0; pass < 2 && pc < 0; pass++)
                for (int c = 0; c < n && pc < 0; c++) {
                    if (isp[c]) continue;
                    if ((pass == 0) == (used[c] != 0)) continue;
                    for (int r = i; r < K; r++) if (M[r * n + c]) { pc = c; pr = r; break; }
                }
            if (pc < 0) { ok = 0; break; }
            if (!used[pc]) newp++;
            isp[pc] = 1;
            if (pr != i) for (int c = 0; c < n; c++) { unsigned char t = M[i*n+c]; M[i*n+c] = M[pr*n+c]; M[pr*n+c] = t; }
            int iv = INV[M[i * n + pc]];
            for (int c = 0; c < n; c++) M[i * n + c] = (unsigned char)MUL[iv][M[i * n + c]];
            for (int r = 0; r < K; r++) if (r != i && M[r * n + pc]) {
                int f = M[r * n + pc];
                for (int c = 0; c < n; c++) M[r * n + c] ^= (unsigned char)MUL[f][M[i * n + c]];
            }
        }
        if (!ok) { fprintf(stderr, "rank deficient generator\n"); return 2; }
        if (newp == 0) { free(isp); break; }
        for (int c = 0; c < n; c++) if (isp[c]) used[c] = 1;
        memcpy(G + (size_t)ninfo * K * n, M, (size_t)K * n);
        rnk[ninfo] = newp;
        ninfo++;
        free(isp);
    }
    R = malloc(sizeof(vec) * (size_t)ninfo * K * 8);
    S = malloc(sizeof(syn) * (size_t)ninfo * K * 8);
    unsigned char *tmp = malloc(n);
    for (int j = 0; j < ninfo; j++)
        for (int i = 0; i < K; i++)
            for (int l = 1; l < 8; l++) {
                const unsigned char *row = G + ((size_t)j * K + i) * n;
                for (int c = 0; c < n; c++) tmp[c] = (unsigned char)MUL[l][row[c]];
                pack(tmp, &R[((size_t)j * K + i) * 8 + l]);
                syn s; memset(&s, 0, sizeof s);
                for (int a = 0; a < kk; a++) {
                    int acc = 0;
                    for (int c = 0; c < n; c++) acc ^= MUL[H[a * n + c]][tmp[c]];
                    for (int b = 0; b < 3; b++) if (acc >> b & 1) s.s[b] |= 1ULL << a;
                }
                S[((size_t)j * K + i) * 8 + l] = s;
            }
    long long L = 0;
    int p;
    const char *status = "CAPPED";
    for (p = 1; p <= K; p++) {
        if (PMAX > 0 && p > PMAX) break;
        for (int j = 0; j < ninfo; j++) {
            curj = j; curp = p;
            vec z; syn sz; memset(&z, 0, sizeof z); memset(&sz, 0, sizeof sz);
            dfs(0, 0, &z, &sz);
            if (stopflag) break;
            long long Lp = 0;
            for (int jj = 0; jj < ninfo; jj++) {
                int pp = (jj <= j) ? p + 1 : p;
                int v = pp - (K - rnk[jj]);
                if (v > 0) Lp += v;
            }
            L = Lp;
            if (L >= U) break;
        }
        if (stopflag) { status = "BELOW_T"; break; }
        if (L >= U) { status = "EXACT"; break; }
    }
    if (p > K && !stopflag && L < U) { status = "EXACT"; L = U; } /* exhausted all messages */
    if (U >= (1LL << 40)) printf("INF %lld %s\n", L, status);
    else {
        printf("%lld %lld %s\n", U, L, status);
        for (int c = 0; c < n; c++) printf("%d ", wit[c]);
        printf("\n");
    }
    return 0;
}
