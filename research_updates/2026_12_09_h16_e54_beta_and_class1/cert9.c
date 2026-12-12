#include <stdint.h>
#include <string.h>
/* Same algorithm as lib9's gf2_echelon_insert_s9, plus a parallel GF(2) tag row:
   whenever pivot row p_row is XORed into cur_row, tags[p_row] is XORed into tags[cur_row]. */
int gf2_echelon_insert_tag(uint64_t *rows, int cur_row, int n_col_words, int *piv_row_idx,
                           int n_cols, uint64_t *tags, int n_tw) {
    uint64_t *row = rows + (size_t)cur_row * n_col_words;
    uint64_t *tg = tags + (size_t)cur_row * n_tw;
    for (int w = 0; w < n_col_words; w++) {
        while (row[w] != 0ULL) {
            int bit = __builtin_ctzll(row[w]);
            int col = (w << 6) + bit;
            if (col >= n_cols) return -1;
            int p_row = piv_row_idx[col];
            if (p_row >= 0) {
                const uint64_t *prow = rows + (size_t)p_row * n_col_words;
                for (int k = w; k < n_col_words; k++) row[k] ^= prow[k];
                const uint64_t *ptg = tags + (size_t)p_row * n_tw;
                for (int k = 0; k < n_tw; k++) tg[k] ^= ptg[k];
            } else {
                piv_row_idx[col] = cur_row;
                return col;
            }
        }
    }
    return -1;
}
