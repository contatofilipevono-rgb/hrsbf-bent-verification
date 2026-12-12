#!/usr/bin/env python3
"""test_xl3_witness.py: automatic tests for xl3_quad_closer --emit-witness and verify_xl3_witness.py.

Usage: python3 test_xl3_witness.py [--orig <original xl3_quad_closer.cpp>] [--threads 1,4]

  T1 corpus: seeded random low-rank quadratic systems (Boolean ring), searched until there are
     UNSAT cases closing during the insertion of the q_i (pass 0), in pass 1, pass 2 and pass 3
     (pass 2/3 need intermediate degree<=2 drops), plus SAT cases.
  T2 every UNSAT witness verifies; small cases (D <= 12) are also confirmed UNSAT by brute force;
     the witness is byte-identical across runs and OpenMP thread counts.
  T3 negative tests (each must make the verifier FAIL): one witness entry removed, one multiplier
     changed, one source index changed, one drop-support entry removed, one character of the JSON
     altered, D changed; one monomial of a used input equation changed (hash check, and the
     algebra alone with --ignore-hash).
  T4 without --emit-witness the output is identical to the original binary (all fields but
     time_s), and with --emit-witness stdout is identical too.
Prints one line per test group and ALL PASS at the end (exit 0), else the failures (exit 1).
Needs only the standard library, g++ with OpenMP, and the three files in this folder.
"""
import argparse, json, os, random, struct, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import verify_xl3_witness as V

FAILS = []


def check(cond, msg):
    if not cond:
        FAILS.append(msg)
        print('  FAIL', msg)


# ---------------------------------------------------------------- synthetic systems
def pack(mon):
    v = 0
    for k, x in enumerate(mon):
        v |= (x + 1) << (8 * k)
    return v


def write_bin(path, D, eqs):
    with open(path, 'wb') as f:
        f.write(struct.pack('<ii', D, len(eqs)))
        for e in eqs:
            ms = [pack(m) for m in e]
            f.write(struct.pack('<i', len(ms)) + struct.pack(f'<{len(ms)}I', *ms))


def lowrank_eq(D, rng, h):
    """sum of h products of random affine forms + random affine part (Boolean ring)."""
    P = set()
    for _ in range(h):
        a = [i for i in range(D) if rng.random() < .5]
        b = [i for i in range(D) if rng.random() < .5]
        ca, cb = rng.random() < .5, rng.random() < .5
        for i in a:
            for j in b:
                P ^= {tuple(sorted({i, j}))}
            if cb:
                P ^= {(i,)}
        if ca:
            for j in b:
                P ^= {(j,)}
        if ca and cb:
            P ^= {()}
    for i in range(D):
        if rng.random() < .5:
            P ^= {(i,)}
    if rng.random() < .5:
        P ^= {()}
    return sorted(P)


def brute_unsat(D, eqs):
    masks = [[sum(1 << v for v in m) for m in e] for e in eqs]
    for x in range(1 << D):
        if all(sum((x & m) == m for m in e) % 2 == 0 for e in masks):
            return False
    return True


# ---------------------------------------------------------------- running the tools
def run(binary, inp, wit=None, threads=None):
    env = dict(os.environ)
    if threads:
        env['OMP_NUM_THREADS'] = str(threads)
    cmd = [binary, inp] + (['--emit-witness', wit] if wit else [])
    p = subprocess.run(cmd, capture_output=True, text=True, env=env, check=True)
    out = json.loads(p.stdout)
    out.pop('time_s')
    return out


def verify(inp, wit, ignore_hash=False):
    try:
        V.verify(inp, wit, ignore_hash)
        return True
    except (V.Fail, ValueError, KeyError, TypeError, struct.error):
        return False


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--orig', default=os.path.join(HERE, 'orig_xl3_quad_closer.cpp'))
    ap.add_argument('--threads', default='1,4')
    a = ap.parse_args()
    tmp = tempfile.mkdtemp(prefix='xl3w_')
    newb, origb = os.path.join(tmp, 'new'), os.path.join(tmp, 'orig')
    flags = ['-O3', '-march=native', '-fopenmp', '-std=c++17']
    subprocess.run(['g++', *flags, '-Wall', '-Wextra', '-Werror', '-o', newb,
                    os.path.join(HERE, 'xl3_quad_closer.cpp')], check=True)
    have_orig = os.path.exists(a.orig)
    if have_orig:
        subprocess.run(['g++', *flags, '-o', origb, a.orig], check=True)

    # T1 corpus
    want = {('unsat', 0): 1, ('unsat', 1): 6, ('unsat', 2): 6, ('unsat', 3): 4, ('sat', None): 6}
    got = {k: [] for k in want}
    rng = random.Random(20261211)
    for t in range(20000):
        if all(len(got[k]) >= want[k] for k in want):
            break
        D = rng.randint(6, 16)
        nq = rng.randint(D, 2 * D) if t % 3 else rng.randint(2, 3 * D)
        eqs = [lowrank_eq(D, rng, rng.randint(1, 2 if t % 3 else 4)) for _ in range(nq)]
        path = os.path.join(tmp, f'c{t}.bin')
        write_bin(path, D, eqs)
        out = run(newb, path)
        key = ('unsat', out['passes']) if out['unsat'] else ('sat', None)
        if key in got and len(got[key]) < want[key]:
            got[key].append((path, D, eqs, out))
        else:
            os.remove(path)
    for k in want:
        check(len(got[k]) >= want[k], f'T1 corpus: only {len(got[k])} cases of {k}')
    print('T1 corpus:', {f'{k[0]}{"" if k[1] is None else "@pass" + str(k[1])}': len(v) for k, v in got.items()})
    unsat_cases = [c for k, v in got.items() if k[0] == 'unsat' for c in v]

    # T2 positive verification, brute force, determinism
    nbrute = 0
    for path, D, eqs, out in unsat_cases:
        wits = []
        for th in a.threads.split(','):
            w = path + f'.t{th}.json'
            check(run(newb, path, w, th) == out, f'T2 {path}: stdout differs with witness (threads {th})')
            wits.append(open(w, 'rb').read())
        check(len(set(wits)) == 1, f'T2 {path}: witness not deterministic across thread counts')
        wit = path + '.json'
        open(wit, 'wb').write(wits[0])
        check(verify(path, wit), f'T2 {path}: valid witness rejected')
        wj = json.loads(wits[0])
        check(wj['pass'] == out['passes'], f'T2 {path}: witness pass differs')
        if out['passes'] >= 2:
            check(len(wj['drops']) > 0, f'T2 {path}: pass-{out["passes"]} closure without drops')
        if D <= 12:
            check(brute_unsat(D, eqs), f'T2 {path}: brute force finds a solution')
            nbrute += 1
    ndrops = sum(len(json.load(open(c[0] + '.json'))['drops']) for c in unsat_cases)
    print(f'T2 positive: {len(unsat_cases)} witnesses verified ({ndrops} drops in all), '
          f'{nbrute} confirmed by brute force, deterministic across OMP threads {a.threads}')

    # T3 negative tests
    def mutated(wit, fn):
        w = json.load(open(wit))
        fn(w)
        p = wit + '.bad.json'
        json.dump(w, open(p, 'w'))
        return p
    nneg = 0
    for path, D, eqs, out in unsat_cases:
        wit = path + '.json'
        w0 = json.load(open(wit))
        mut = [('remove final entry', lambda w: w['final'].pop(len(w['final']) // 2)),
               ('change j of a final entry', lambda w: w['final'].__setitem__(
                   0, [w['final'][0][0], (w['final'][0][1] + 1) % D if w['final'][0][1] >= 0 else 0])),
               ('change s of a final entry', lambda w: w['final'].__setitem__(
                   -1, [(w['final'][-1][0] + 1) % w['n_q'], w['final'][-1][1]])),
               ('change D', lambda w: w.__setitem__('D', w['D'] + 1))]
        if w0['drops']:
            mut.append(('remove drop-support entry', lambda w: w['drops'][-1]['support'].pop(0)))
        for name, fn in mut:
            check(not verify(path, mutated(wit, fn)), f'T3 {path}: accepted after "{name}"')
            nneg += 1
        raw = open(wit).read()
        pos = raw.index('"final":[[') + 10                 # first digit of the first final entry
        bad = raw[:pos] + str((int(raw[pos]) + 1) % 10) + raw[pos + 1:]
        open(wit + '.chr.json', 'w').write(bad)
        check(not verify(path, wit + '.chr.json'), f'T3 {path}: accepted after one JSON character changed')
        # input mutation: change one monomial of an equation used in the final support
        s = next(e[0] for e in w0['final'] if e[0] < len(eqs))
        eq2 = [list(e) for e in eqs]
        m = list(eq2[s][-1]) if eq2[s] else []
        new = tuple(sorted(set(m) ^ {D - 1})) if len(set(m) ^ {D - 1}) <= 2 else tuple(m[:1])
        eq2[s] = sorted(set(map(tuple, eq2[s])) ^ {tuple(m), new})
        bad_in = path + '.bad.bin'
        write_bin(bad_in, D, eq2)
        check(not verify(bad_in, wit), f'T3 {path}: altered input accepted (hash)')
        check(not verify(bad_in, wit, ignore_hash=True), f'T3 {path}: altered input accepted (algebra)')
        nneg += 3
    print(f'T3 negative: {nneg} tampered witnesses/inputs, all rejected' if not any(
        f.startswith('T3') for f in FAILS) else 'T3 negative: FAILURES above')

    # T4 identical behaviour without the flag
    allc = [c for v in got.values() for c in v]
    for path, D, eqs, out in allc:
        if have_orig:
            check(run(origb, path) == out, f'T4 {path}: output differs from the original binary')
        if not out['unsat']:
            w = path + '.sat.json'
            check(run(newb, path, w) == out and not os.path.exists(w),
                  f'T4 {path}: SAT case with --emit-witness changed output or wrote a witness')
    print(f'T4 identity: {len(allc)} cases, new binary = original binary (all fields but time_s)'
          if have_orig else 'T4 identity: original source not found, compared new binary with/without flag only')
    print('ALL PASS' if not FAILS and have_orig else f'{len(FAILS)} FAILURES' if FAILS else
          'PASS (without the comparison against the original binary)')
    return 0 if not FAILS else 1


if __name__ == '__main__':
    sys.exit(main())
