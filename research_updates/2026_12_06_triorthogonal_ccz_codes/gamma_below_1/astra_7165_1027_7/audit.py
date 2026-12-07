"""Exact binary puncture audit. Python 3.10+, standard library. See README.md."""
import argparse
import itertools
import json
import random
from collections import Counter
from pathlib import Path

REPS = (23,29,43,53,71,77,83,89,101,113,139,149,163,169,197,209,275,281,293,329)


def field(m, modulus=None):
    size = 1 << m
    candidates = [modulus] if modulus is not None else range(size+1, 2*size, 2)
    for p in candidates:
        if not size <= p < 2*size:
            continue
        powers, seen, x = [], set(), 1
        while x and x not in seen:
            seen.add(x)
            powers.append(x)
            x <<= 1
            if x & size:
                x ^= p
        if x == 1 and len(powers) == size-1:
            logs = [0]*size
            for i, x in enumerate(powers):
                logs[x] = i
            return p, powers, logs
    raise ValueError("The modulus must make x primitive; convert input to such a basis.")


def pack(points):
    mask = 0
    for x in points:
        mask |= 1 << x
    return mask


def support(row):
    while row:
        bit = row & -row
        yield bit.bit_length()-1
        row ^= bit


def parent(m, powers, logs):
    size = 1 << m
    variables = [pack(x for x in range(size) if x >> i & 1) for i in range(m)]
    rows = [(1 << size)-1]
    for degree in range(1, (3 if m == 12 else 4)+1):
        for inds in itertools.combinations(range(m), degree):
            r = rows[0]
            for i in inds:
                r &= variables[i]
            rows.append(r)
    if m == 12:
        for a in REPS:
            values = [0]+[powers[a*logs[x] % (size-1)] for x in range(1,size)]
            rows.extend(pack(x for x,y in enumerate(values) if y >> i & 1) for i in range(m))
    return rows


def rank(rows):
    basis = {}
    for row in rows:
        while row:
            i = row.bit_length()-1
            if i not in basis:
                basis[i] = row
                break
            row ^= basis[i]
    return len(basis)


def systematic(rows, gamma):
    rows = rows.copy()
    for i, p in enumerate(gamma):
        flag = 1 << p
        j = next((j for j in range(i,len(rows)) if rows[j] & flag), None)
        if j is None:
            raise ValueError(f"Restriction loses rank at pivot {i} (point {p})")
        rows[i], rows[j] = rows[j], rows[i]
        pivot = rows[i]
        for j in range(len(rows)):
            if j != i and rows[j] & flag:
                rows[j] ^= pivot
    erased = pack(gamma)
    for i,row in enumerate(rows):
        assert row & erased == (1 << gamma[i] if i < len(gamma) else 0)
    return [row & ~erased for row in rows]


def z8(rows, k):
    for i, a in enumerate(rows):
        assert (a.bit_count() + (i < k)) % 8 == 0
        for j in range(i):
            ab = a & rows[j]
            assert ab.bit_count() % 4 == 0
            for h in range(j):
                assert (ab & rows[h]).bit_count() % 2 == 0


def opb(path, rows, k, kept, target):
    # Pseudo-Boolean integer arithmetic, all variables Boolean.
    loc = {x:i+1 for i,x in enumerate(kept)}
    fresh = len(kept)+1
    def terms(items):
        return " ".join(f"{c:+d} x{i}" for c,i in items)
    with open(path,"w",encoding="ascii") as f:
        print("* Feasible iff a nontrivial Z logical has weight < target",file=f)
        print(terms((-1,j) for j in loc.values()),">=",1-target,";",file=f)
        logical = []
        for i,row in enumerate(rows):
            expr = [(1,loc[x]) for x in support(row)]
            if i < k:
                logical.append(fresh)
                expr.append((-1,fresh))
                fresh += 1
            max_half = min(row.bit_count(),target-1)//2
            for b in range(max_half.bit_length()):
                expr.append((-(2 << b),fresh))
                fresh += 1
            print(terms(expr),"= 0 ;",file=f)
        print(terms((1,i) for i in logical),">= 1 ;",file=f)


def frob_orbit(x,powers,logs):
    if x == 0:
        return {0}
    result = set()
    while x not in result:
        result.add(x)
        x = powers[2*logs[x] % len(powers)]
    return result


def affine_scan(gamma, powers, logs, full):
    # GF(4)^6 coordinates: digits 0,1,w,1+w; w = alpha^1365.
    w = powers[1365]
    times_w = [0]+[powers[(logs[x]+1365)%4095] for x in range(1,4096)]
    assert times_w[w] == (1 ^ w)
    decoded = [0]*4096
    for u in range(4096):
        for j in range(6):
            d = (u >> (2*j)) & 3
            if d & 1:
                decoded[u] ^= 1 << j
            if d & 2:
                decoded[u] ^= times_w[1 << j]
    assert len(set(decoded)) == 4096
    coords = {x:u for u,x in enumerate(decoded)}
    pts = [coords[x] for x in gamma]
    def four(u):
        wu = coords[times_w[decoded[u]]]
        return (0,u,wu,u ^ wu)
    def vectors(pivot, excluded):
        free = [j for j in range(pivot+1,6) if j != excluded]
        for digits in itertools.product(range(4),repeat=len(free)):
            yield (1 << (2*pivot)) | sum(d << (2*j) for d,j in zip(digits,free))
    hist, best, witness, directions = Counter(), 0, None, 0
    for i,j in itertools.combinations(range(6),2):
        for a in vectors(i,j):
            aa = four(a)
            for b in vectors(j,-1):
                bb = four(b)
                directions += 1
                counts = Counter(u ^ aa[(u >> (2*i)) & 3] ^ bb[(u >> (2*j)) & 3] for u in pts)
                hist[0] += 256 - len(counts)
                hist.update(counts.values())
                origin, t = max(counts.items(), key=lambda pair:pair[1])
                if t > best:
                    best = t
                    witness = sorted(decoded[origin ^ x ^ y] for x in aa for y in bb)
                if t >= 8 and not full:
                    return directions, best, witness, None
    assert directions == 93093 and sum(hist.values()) == 23831808
    assert sum(t*c for t,c in hist.items()) == len(gamma)*directions
    return directions, best, witness, dict(sorted(hist.items()))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input",type=Path,help="JSON format in README")
    parser.add_argument("--demo",action="store_true",help="Independent EXT12 control, never the named candidate")
    parser.add_argument("--full",action="store_true",help="Complete affine-plane histogram, even after finding a witness")
    parser.add_argument("--z8",action="store_true",help="Check every post-puncture single/pair/triple equation")
    parser.add_argument("--export",type=Path,help="Export binary rows as hexadecimal integers")
    parser.add_argument("--opb",type=Path,help="Export exact relative-distance decision instance")
    args = parser.parse_args()
    if not __debug__:
        parser.error("Run without -O; assertions are part of the verifier")
    if bool(args.input) == args.demo:
        parser.error("Choose exactly one of --input and --demo")
    cfg = json.loads(args.input.read_text()) if args.input else {"m":12}
    m = cfg["m"]
    if m not in (12,13):
        parser.error("Use m=12 (EXT12) or 13 (RM4)")
    p,powers,logs = field(m,cfg.get("modulus"))
    if args.demo:
        gamma = set()
        order = list(range(2,4096))
        random.Random(20261206).shuffle(order)
        for x in order:
            orb = frob_orbit(x,powers,logs)
            if len(orb) == 12:
                gamma.update(orb)
            if len(gamma) == 420:
                break
    elif "points" in cfg:
        gamma = set(cfg["points"])
        assert len(gamma) == len(cfg["points"])
    else:
        rep = cfg["representatives"]
        if cfg.get("format","field_elements") == "exponents":
            rep = [powers[i] for i in rep]
        gamma = set.union(*(frob_orbit(x,powers,logs) for x in rep))
    gamma = sorted(gamma)
    assert gamma and all(0 <= x < (1 << m) for x in gamma)
    rows = parent(m,powers,logs)
    assert rank(rows) == len(rows) == (539 if m == 12 else 1093)
    excluded = set(gamma)
    kept = [x for x in range(1 << m) if x not in excluded]
    k,n = len(gamma),len(kept)
    print("demo",args.demo,"m",m,"modulus",hex(p),"k",k,"n",n,flush=True)
    if m == 12:
        dirs,best,plane,hist = affine_scan(gamma,powers,logs,args.full)
        pm = pack(plane)
        assert all((pm & row).bit_count()%2 == 0 for row in rows)
        print("directions_examined",dirs,"largest_seen",best,"plane",plane,"physical_Z",sorted(set(plane)-excluded))
        if hist:
            print("complete_histogram",hist)
    restricted = systematic(rows,gamma)
    assert rank(restricted) == len(rows)
    if m == 12:
        z = pm & ~pack(gamma)
        synd = [(z&r).bit_count()%2 for r in restricted]
        assert any(synd[:k]) and not any(synd[k:])
        print("verified upper bound",z.bit_count())
    target = n//k + 1
    print("rank",len(rows),"s",len(rows)-k,"target",target,flush=True)
    if args.z8:
        z8(restricted,k)
        print("all Z8 equations passed",flush=True)
    if args.export:
        # Bit positions are original field elements; omit holes using 'kept'.
        args.export.write_text(json.dumps(dict(m=m,modulus=p,kept=kept,gamma=gamma,
            GL=[hex(r) for r in restricted[:k]],GS=[hex(r) for r in restricted[k:]],sigma=7)))
    if args.opb:
        opb(args.opb,restricted,k,kept,target)
        print("OPB exported; a checked UNSAT proof is required for a lower bound")


if __name__ == "__main__":
    main()

