"""Exact integer subgroup energies. Coordinates are in the power basis of 1+rho."""
import json
import sys
from pathlib import Path
from random import Random
import numpy as np
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from export import CHART,linear_combination,read_tables
from pencils import bits,dot,radical_basis

def power_order():
    # (1+rho)^15,...,(1+rho)^0 is adapted to the kernel chain W_1,...,W_16.
    v=1; basis=[]
    for _ in range(16):
        basis.insert(0,v)
        v^=((v<<1)|(v>>15))&65535
    xs=np.zeros(1,dtype=np.uint16)
    for v in basis: xs=np.concatenate((xs,xs^v))
    assert len(np.unique(xs))==65536 and all((int(x)>>8)==(int(x)&255) for x in xs[:256])
    return xs

def walsh(A):
    a=A.copy()
    for k in range(16):
        view=a.reshape(-1,2,1<<k)
        lhs=view[:,0].copy()
        view[:,0]+=view[:,1]
        view[:,1]=lhs-view[:,1]
    return a

def all_energies(signs,order):
    # Every extension W_d + <b> uses precisely W_d and its translate W_d+b.
    c=walsh(walsh(signs)**2)//65536
    c=c[order]
    ext=[]
    for d in range(16):
        sums=c.reshape(-1,1<<d).sum(axis=1)
        ext.append(sums[0]-65536+sums[1:])
    return ext

def chain(signs,order):
    g=signs[order]
    out=[]
    for d in range(17):
        out.append(int(g@g)-65536)
        if d<16:g=g[::2]+g[1::2]
    return np.array(out,dtype=np.int64)

def audit(label,origin,directions):
    order=power_order()
    diag=np.arange(256)*257
    assert not origin[diag].any() and not directions[:,diag].any()
    rng=Random(668)
    def vector():
        mask=rng.getrandbits(len(directions))
        return np.bitwise_xor.reduce(directions[list(bits(mask))],axis=0)
    # XOR is on function values only. Energies themselves are always summed over Z.
    bit_or=np.zeros(17,dtype=np.int64); fifth=bit_or.copy()
    mod=(1<<33)-1
    ext_summary=None
    for c in range(10):
        layer=[origin^vector()]
        for _ in range(5):
            v=vector();layer += [f^v for f in layer]
        derivative=np.zeros(17,dtype=np.int64)
        for i,f in enumerate(layer):
            s=1-2*f.astype(np.int64)
            e=chain(s,order)
            bit_or|=e&mod; derivative^=e&mod
            if c==0 and i==0:
                ext=all_energies(s,order)
                assert all(int(v[0])==e[j+1] for j,v in enumerate(ext))
                # Independent checks from coset squares, including off-diagonal extensions.
                for j,arr in enumerate(ext):
                    idx=len(arr)-1
                    g=s[order].reshape(-1,1<<j).sum(axis=1)
                    pairs=np.arange(len(g))^(idx+1)
                    assert int(g@g+g@g[pairs])-65536==int(arr[idx])
                ext_summary=dict(n_by_d=[len(v) for v in ext],zero_counts=[int((v==0).sum()) for v in ext])
        fifth |= derivative
    return dict(label=label,dim=len(directions),extension_control=ext_summary,
                observed_nonzero=list(map(hex,bit_or)),degree_ge_5=list(map(hex,fifth)),n_cubes=10)

def e0charts():
    T=read_tables()
    # Unpack one 256-bit u-table per z, then permute to ordinary x=(u,u+z).
    idx=np.arange(65536)
    addr=256*((idx>>8)^(idx&255))+(idx&255)
    physical=np.array([np.unpackbits(np.frombuffer(b''.join(v.to_bytes(32,'little') for v in row),dtype=np.uint8),bitorder='little')[addr] for row in T])
    dirs=np.array([np.bitwise_xor.reduce(physical[list(bits(w))],axis=0) for w in CHART])
    masks=[0x2049e8a111,0x10028905d12]
    ker=radical_basis(masks,102)
    basis=np.array([np.bitwise_xor.reduce(dirs[list(bits(w))],axis=0) for w in ker])
    for profile in ('01','10','11'):
        target=tuple(map(int,profile))
        cols=[tuple(m>>i&1 for m in masks) for i in range(102)]
        shift=1<<cols.index(target) if target in cols else (1<<cols.index((1,0)))|(1<<cols.index((0,1)))
        assert tuple(dot(m,shift) for m in masks)==target
        origin=np.bitwise_xor.reduce(dirs[list(bits(shift))],axis=0)
        yield profile,origin,basis

def k1chart():
    sys.path.insert(0,str(HERE.parents[3]/'research_updates'/'2026_11_17_h16_c99_carbon_hard'))
    import SOLVE_B000_K1_XL4_33QUARTICS as lib
    root,ind,ori,km,k9,_,_,tbl=lib.pilot.setup_k1_root('energy_k1')
    _,sr=lib.pilot.get_rep_state(11,root,ind,ori,km,k9,tbl)
    assert (111-len(sr['_lin_pivs']),len(sr['_quad_ids']),len(sr['_cub_ids']))==(99,20,370)
    O,B=lib.build_b000_tt_111()
    active=sorted(set(range(111))-set(sr['_lin_pivs']))
    o,b,_,_=lib.s60c.build_affine_tt_basis(O,B,sr['_lin_pivs'],active)
    return np.array(o,dtype=np.uint8).reshape(65536),np.array(b,dtype=np.uint8).reshape(99,65536),sr,tbl,active

def subgroup_energy(signs, generators):
    """Any linear H, via Walsh power on its annihilator, with exact division."""
    generators=list(generators)
    if any(v<0 or v>=65536 for v in generators):
        raise ValueError('Expected 16-bit generators')
    orth=radical_basis(generators,16)
    pts=np.zeros(1,dtype=np.uint16)
    for v in orth:pts=np.concatenate((pts,pts^v))
    spectrum=walsh(np.asarray(signs,dtype=np.int64))
    numerator=int(spectrum[pts]@spectrum[pts])
    value,remainder=divmod(numerator,len(pts))
    assert remainder==0
    return value-65536