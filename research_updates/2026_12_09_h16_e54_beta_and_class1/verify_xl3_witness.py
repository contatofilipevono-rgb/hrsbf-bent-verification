#!/usr/bin/env python3
"""verify_xl3_witness.py: independent check of an xl3_quad_closer --emit-witness certificate.

Usage: python3 verify_xl3_witness.py <input.bin> <witness.json> [--ignore-hash]

Works in the Boolean ring F2[x_0..x_{D-1}]/(x_i^2 + x_i). A monomial is the bitmask of its
variables (0 = the constant 1, so x_i^2 = x_i holds by construction); a polynomial is the set of
its monomials and the sum is the symmetric difference. Every monomial of the input is taken as
written (degree 3 included), so nothing the closer might skip is skipped here.

Accepts only if
  * the input parses exactly and its FNV-1a-64 matches the witness (unless --ignore-hash),
  * every support entry is q_s, x_j*q_s or x_j*drop_k with valid indices, k < current drop id,
  * every listed drop, rebuilt as the XOR of its support, has degree <= 2,
  * the XOR of the final support is exactly the constant 1, i.e. 0 = 1 in the ideal.
Exit 0 and "VERIFIED UNSAT" on success, exit 1 and "FAIL: ..." otherwise. Standard library only.
"""
import json
import struct
import sys


class Fail(Exception):
    pass


def fnv1a64(data):
    h = 0xcbf29ce484222325
    for b in data:
        h = ((h ^ b) * 0x100000001b3) & 0xFFFFFFFFFFFFFFFF
    return h


def read_input(data):
    if len(data) < 8:
        raise Fail('input too short')
    D, nq = struct.unpack_from('<ii', data, 0)
    if not (1 <= D <= 64) or nq < 0:
        raise Fail(f'bad header D={D} n_q={nq}')
    off, eqs = 8, []
    for _ in range(nq):
        if off + 4 > len(data):
            raise Fail('truncated input')
        (ln,) = struct.unpack_from('<i', data, off)
        off += 4
        if ln < 0 or off + 4 * ln > len(data):
            raise Fail('truncated input')
        poly = set()
        for pm in struct.unpack_from(f'<{ln}I', data, off):
            if pm >> 24:
                raise Fail('monomial with a 4th byte')
            mon = 0
            for k in range(3):
                b = (pm >> (8 * k)) & 0xFF
                if b:
                    if b - 1 >= D:
                        raise Fail(f'variable {b - 1} >= D')
                    mon |= 1 << (b - 1)
            poly ^= {mon}
        off += 4 * ln
        eqs.append(poly)
    if off != len(data):
        raise Fail('trailing bytes in input')
    return D, nq, eqs


def times_var(poly, j):
    out, bit = set(), 1 << j
    for m in poly:
        out ^= {m | bit}
    return out


def degree(poly):
    return max((bin(m).count('1') for m in poly), default=-1)


def verify(input_path, witness_path, ignore_hash=False):
    data = open(input_path, 'rb').read()
    D, nq, eqs = read_input(data)
    w = json.load(open(witness_path))
    if w.get('format') != 'xl3-iter-witness/1':
        raise Fail('unknown witness format')
    if (w.get('D'), w.get('n_q')) != (D, nq):
        raise Fail('D / n_q do not match the input')
    if not ignore_hash and w.get('input_fnv1a64') != f'{fnv1a64(data):016x}':
        raise Fail('input hash mismatch')
    drops = {}

    def row(entry, limit):
        if not (isinstance(entry, list) and len(entry) == 2 and all(type(v) is int for v in entry)):
            raise Fail(f'bad support entry {entry!r}')
        s, j = entry
        if 0 <= s < nq:
            base = eqs[s]
        elif nq <= s < nq + limit and (s - nq) in drops:
            base = drops[s - nq]
        else:
            raise Fail(f'support entry {entry} refers to an unknown or later source')
        if j == -1:
            if s >= nq:
                raise Fail(f'drop used without a multiplier: {entry}')
            return base
        if not 0 <= j < D:
            raise Fail(f'bad multiplier index in {entry}')
        return times_var(base, j)

    def xor_support(sup, limit):
        if not isinstance(sup, list) or len(set(map(tuple, sup))) != len(sup):
            raise Fail('support is not a list of distinct entries')
        acc = set()
        for e in sup:
            acc ^= row(e, limit)
        return acc

    last = -1
    for d in w.get('drops', []):
        k = d.get('id')
        if type(k) is not int or k <= last:
            raise Fail('drop ids must be increasing integers')
        poly = xor_support(d.get('support'), k)
        if degree(poly) > 2:
            raise Fail(f'drop {k} has degree {degree(poly)} > 2')
        drops[k], last = poly, k
    final = xor_support(w.get('final'), last + 1)
    if final != {0}:
        raise Fail(f'final XOR is not the constant 1 ({len(final)} monomials, degree {degree(final)})')
    return len(w['final']), len(drops)


if __name__ == '__main__':
    args = [a for a in sys.argv[1:] if a != '--ignore-hash']
    if len(args) != 2:
        sys.exit(__doc__)
    try:
        nf, nd = verify(args[0], args[1], '--ignore-hash' in sys.argv)
    except (Fail, OSError, ValueError, KeyError, TypeError, struct.error) as e:
        print(f'FAIL: {e}')
        sys.exit(1)
    print(f'VERIFIED UNSAT: final support {nf} rows, {nd} drops, 0 = 1 in F2[x]/(x_i^2+x_i)')
