import ctypes
from itertools import combinations
from random import Random
from time import perf_counter
from one_bit_cuts import basis, bits, exact_pencil_witness, polar_cuts, polar_matrices, small_u_pencil_cuts

def dot(x,y): return (x&y).bit_count() & 1
def mul(rows,x): return sum(dot(r,x)<<i for i,r in enumerate(rows))
rng=Random(172)
for d in range(4,9):
    for _ in range(8):
        while True:
            rows=[0]*d
            for a,b in combinations(range(d),2):
                if rng.getrandbits(1):
                    rows[a]^=1<<b
                    rows[b]^=1<<a
            if len(basis(rows))==4:
                break
        found={n for n,_ in polar_cuts([rows],perf_counter()+1)}
        assert len(found)==15
        for normal in range(1,1<<d):
            pivot=next(bits(normal))
            k=[(1<<i) ^ (((normal>>i)&1)<<pivot) for i in range(d) if i!=pivot]
            restriction=[sum(dot(mul(rows,x),y)<<j for j,y in enumerate(k)) for x in k]
            assert len(basis(restriction))==(2 if normal in found else 4)

for _ in range(200):
    n,z,u=6,3,4
    forbidden=[rng.randrange(1<<n) for _ in range(rng.randrange(4))]
    cols=[[rng.randrange(1<<n) for _ in range(u)] for _ in range(z)]
    for alpha in range(1,1<<z):
        def valid(w):
            r=[sum(dot(w,c)<<i for i,c in enumerate(row)) for row in cols]
            beta=r[next(bits(alpha))]
            return beta and all(val==(beta if ((alpha>>j)&1) else 0) for j,val in enumerate(r)) and not any(dot(f,w) for f in forbidden)
        w=exact_pencil_witness(alpha,forbidden.copy(),cols,z,u)
        assert bool(w)==any(valid(w) for w in range(1,1<<n))
        assert w is None or valid(w)
for offset in (7, 10, 61, 65):
    pairs = [(1 << i) | (1 << j) for i, j in combinations(range(5), 2)]
    tbl = {"n": 5, "off2": offset, "off1": offset+10, "pair2_list": pairs, "n_col_words": 2}
    word = (1 << (offset+10)) | (1 << (offset+4)) | (1 << (offset+1)) | (1 << (offset-1))
    buf = (ctypes.c_uint64 * 4)(0, 0, word & ((1<<64)-1), word >> 64)
    sr = {"_buf": buf, "_lin_pivs": {4: None}, "_quad_ids": [1]}
    active, matrices = polar_matrices(sr, tbl)
    assert active == [0, 1, 2, 3]
    assert matrices == [[4, 4, 3, 0]]
for _ in range(80):
    matrices = [rng.randrange(1 << 9) for _ in range(5)]
    space = [0]
    for matrix in basis(matrices).values():
        space += [m ^ matrix for m in space]
    expected = {}
    for alpha in range(1, 8):
        aa = sum(1 << (3*i) for i in bits(alpha))
        beta_count = sum(aa * beta in space for beta in range(1, 8))
        if beta_count:
            expected[alpha] = (beta_count+1).bit_length()-1
    ranked, complete = small_u_pencil_cuts(matrices, 3, 3, perf_counter()+1)
    assert complete and dict(ranked) == expected

z, u = 48, 5
alpha = (1 << 47) | (1 << 20) | 5
lanes = sum(1 << (i*u) for i in bits(alpha))
matrices = [lanes << j for j in range(4)]
matrices.extend(rng.randrange(1 << (z*u)) for _ in range(80))
start = perf_counter()
ranked, complete = small_u_pencil_cuts(matrices, z, u, start+1)
elapsed = perf_counter()-start
assert complete and dict(ranked)[alpha] == 4
print('PASS: 40 polar systems, 1,400 fixed-normal checks, 4 packed S9 offsets, 80 exact pencil scans')
print(f'Synthetic 48 × 5 pencil with span dimension 84: {elapsed:.3f}s, {len(ranked)} normals')
