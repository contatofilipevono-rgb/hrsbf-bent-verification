#!/usr/bin/env python3
"""verify_h16_proof_tree.py -- independent checker for `--emit-proof` trees (format h16-proof-tree/1).

Usage: python3 verify_h16_proof_tree.py <proof.json> [--no-state-hash] [--quiet]

Standard library + verify_xl3_witness.py only.  Nothing from the solver is imported or trusted.

Algebra.  Everything lives in the Boolean ring B = F2[x_0..x_110]/(x_i^2 + x_i).  The verifier keeps,
per node, a set L of linear facts (in reduced row-echelon form, pivot = lowest variable of the
reduced form) and a list of rows, every row kept in normal form NF_L (each pivot variable replaced
by its RREF form).  NF_L is a ring homomorphism B -> B/(L), so any identity among the prover's rows
is also an identity among their normal forms; the verifier therefore never needs the prover's
intermediate bit patterns, only the recorded combinations.

Rules a certificate may use (all sound in B):
  * add a linear constraint of the split (the branch hypothesis),
  * XOR of rows already derived,
  * x_v * row for a derived row of degree <= 2,
  * a derived row that is linear becomes a new fact of L (all rows are then re-normalised).
A branch is closed iff the verifier itself obtains the constant 1 (or L becomes inconsistent), or
an XL3 witness built on the verifier's own quadratic rows passes verify_xl3_witness.verify.

Coverage.  A split node lists k linear forms; it must have exactly one child entry for every
right-hand side r in F2^k (2^k entries).  Each entry is CLOSED (derivation from the parent
state), NODE (derivation + subtree), or OUT_OF_SCOPE (declared as covered elsewhere: another shard,
another driver-level branch, a root skipped as already certified).  OPEN / missing entries fail.
The verified claim is printed: the axioms plus the prefix hypotheses are refuted on the whole
in-scope region, and every OUT_OF_SCOPE region is listed by its hypotheses.
"""
import hashlib
import json
import os
import struct
import sys
import tempfile
import zlib

N = 111


class Fail(Exception):
    pass


# --------------------------------------------------------------------------------------------
# Monomial layout: col 0 = 1, cols 1..111 = x_i, then pairs i<j (lex), then triples i<j<k (lex).
# A polynomial is a Python int whose bit c is the coefficient of monomial COLMON[c].
# --------------------------------------------------------------------------------------------
COLMON, MONCOL, MASKP = [], {}, []
BASE2 = 1 + N
BASE3 = BASE2 + N * (N - 1) // 2
NCOLS = BASE3 + N * (N - 1) * (N - 2) // 6


def _build_layout():
    if COLMON:
        return
    COLMON.append(0)
    for i in range(N):
        COLMON.append(1 << i)
    for i in range(N):
        for j in range(i + 1, N):
            COLMON.append((1 << i) | (1 << j))
    for i in range(N):
        for j in range(i + 1, N):
            for k in range(j + 1, N):
                COLMON.append((1 << i) | (1 << j) | (1 << k))
    assert len(COLMON) == NCOLS
    for c, m in enumerate(COLMON):
        MONCOL[m] = c
    acc = [bytearray((NCOLS + 7) // 8) for _ in range(N)]
    for c, m in enumerate(COLMON):
        while m:
            lb = m & -m
            v = lb.bit_length() - 1
            acc[v][c >> 3] |= 1 << (c & 7)
            m ^= lb
    MASKP.extend(int.from_bytes(a, "little") for a in acc)


def bits_of(x):
    """Indices of the set bits of a non-negative int, ascending."""
    s = bin(x)[:1:-1]
    out, i = [], s.find("1")
    while i >= 0:
        out.append(i)
        i = s.find("1", i + 1)
    return out


def from_cols(cols):
    """Polynomial with the given columns toggled (duplicates cancel)."""
    if not cols:
        return 0
    ba = bytearray((max(cols) >> 3) + 1)
    for c in cols:
        ba[c >> 3] ^= 1 << (c & 7)
    return int.from_bytes(ba, "little")


def degree(p):
    if p == 0:
        return -1
    top = p.bit_length() - 1
    return 3 if top >= BASE3 else 2 if top >= BASE2 else 1 if top >= 1 else 0


def pset_to_poly(monos):
    return from_cols([MONCOL[m] for m in monos])


# --------------------------------------------------------------------------------------------
# Linear facts in canonical RREF (pivot = lowest set variable of the reduced form).
# --------------------------------------------------------------------------------------------
class Lin:
    def __init__(self, piv=None):
        self.piv = dict(piv or {})          # pivot var -> (mask including the pivot bit, rhs)

    def copy(self):
        return Lin(self.piv)

    def add(self, vm, rhs):
        """Add <vm,x> = rhs.  Returns the list of new pivots (0 or 1); raises Fail('CONTRA') on 0 = 1."""
        v, r = vm, rhs & 1
        for p, (pv, pr) in self.piv.items():
            if (v >> p) & 1:
                v ^= pv
                r ^= pr
        if v == 0:
            if r:
                raise Fail("CONTRA")
            return []
        b = (v & -v).bit_length() - 1
        for ob, (ov, orr) in list(self.piv.items()):
            if (ov >> b) & 1:
                self.piv[ob] = (ov ^ v, orr ^ r)
        self.piv[b] = (v, r)
        return [b]

    def add_poly(self, poly):
        """Add a derived polynomial of degree <= 1 as a fact."""
        if degree(poly) > 1:
            raise Fail("a derived 'linear' row has degree > 1")
        vm, rhs = 0, poly & 1
        for c in bits_of(poly >> 1):
            vm |= 1 << c
        return self.add(vm, rhs)


class Subst:
    """Image cache for the substitution x_p -> form (the current RREF form of pivot p)."""
    def __init__(self, p, form_mask, rhs):
        self.p, self.bit = p, 1 << p
        self.terms = ([0] if rhs else []) + [1 << t for t in range(N) if (form_mask >> t) & 1 and t != p]
        self.cache = {}

    def image_cols(self, rest):
        cols = self.cache.get(rest)
        if cols is None:
            cols = [MONCOL[rest | t] for t in self.terms]
            self.cache[rest] = cols
        return cols

    def apply(self, g):
        h = g & MASKP[self.p]
        if not h:
            return g
        cols = []
        for c in bits_of(h):
            cols.extend(self.image_cols(COLMON[c] ^ self.bit))
        return (g ^ h) ^ from_cols(cols)


def nf_new_pivots(polys, lin, new_pivs):
    """Re-normalise rows (already in NF for the old facts) after the pivots new_pivs were added."""
    if not new_pivs:
        return polys
    subs = [Subst(p, *lin.piv[p]) for p in new_pivs]
    out = []
    for g in polys:
        for s in subs:
            g = s.apply(g)
        out.append(g)
    return out


def nf_full(g, lin):
    """NF of an arbitrary row (used for products by a pivot variable)."""
    for p in list(lin.piv):
        if g & MASKP[p]:
            g = Subst(p, *lin.piv[p]).apply(g)
    return g


def mul_var(g, v):
    if degree(g) > 2:
        raise Fail("x_v * row requested for a row of degree > 2")
    bit = 1 << v
    return from_cols([MONCOL[COLMON[c] | bit] for c in bits_of(g)])


# --------------------------------------------------------------------------------------------
# Cascade-derivation blobs (written by h16_proof_recorder.encode_cascade).
# --------------------------------------------------------------------------------------------
def _uvarint(buf, pos):
    x = s = 0
    while True:
        b = buf[pos]
        pos += 1
        x |= (b & 0x7F) << s
        if b < 0x80:
            return x, pos
        s += 7


class _Tags:
    """Lazy view of one section's tags: row -> list of source indices, decoded on first use."""
    def __init__(self, data, index, n_src):
        self.data, self.index, self.n_src = data, index, n_src

    def __contains__(self, r):
        return r in self.index

    def __getitem__(self, r):
        kind, a, b = self.index[r]
        d = self.data
        if kind == 0:
            if b - a != (self.n_src + 7) // 8:
                raise Fail("dense tag has the wrong length")
            idx = bits_of(int.from_bytes(d[a:b], "little"))
        else:
            cnt, p = _uvarint(d, a)
            idx, cur = [], -1
            for _ in range(cnt):
                x, p = _uvarint(d, p)
                cur += x + 1
                idx.append(cur)
            if p != b:
                raise Fail("sparse tag payload length mismatch")
        if idx and idx[-1] >= self.n_src:
            raise Fail("tag refers to a source that does not exist")
        return idx


def decode_blob(raw):
    data = zlib.decompress(raw)
    if data[:6] != b"H16C2\n":
        raise Fail("bad cascade blob magic")
    (hl,) = struct.unpack_from("<I", data, 6)
    hdr = json.loads(data[10:10 + hl].decode())
    pos = 10 + hl

    def index_tags(sec, n_src):
        nonlocal pos
        idx = {}
        for r in sec["tag_rows"]:
            kind = data[pos]
            if kind not in (0, 1):
                raise Fail("bad tag kind")
            ln, p = _uvarint(data, pos + 1)
            idx[r] = (kind, p, p + ln)
            pos = p + ln
        if pos > len(data):
            raise Fail("truncated cascade blob")
        return _Tags(data, idx, n_src)

    for rr in hdr["rounds"]:
        rr["tags"] = index_tags(rr, rr["n_w"] + len(rr["xl"]))
    if hdr.get("clean"):
        hdr["clean"]["tags"] = index_tags(hdr["clean"], len(hdr["clean"]["src"]))
    if pos != len(data):
        raise Fail("trailing bytes in cascade blob")
    return hdr


class _Round:
    """One fixpoint round: sources = work rows W (lazy) ++ XL products X; rows E = XOR of sources."""
    def __init__(self, rr, w_get, subs, lin_snapshot):
        self.n_w, self.xl, self.tags = rr["n_w"], rr["xl"], rr["tags"]
        self.w_get, self.subs, self.lin = w_get, subs, lin_snapshot
        self.mw, self.me, self.mx = {}, {}, {}

    def W(self, i):
        if not 0 <= i < self.n_w:
            raise Fail("work-row index out of range")
        if not self.subs:
            return self.w_get(i)
        g = self.mw.get(i)
        if g is None:
            g = self.w_get(i)
            for s in self.subs:
                g = s.apply(g)
            self.mw[i] = g
        return g

    def X(self, j):
        g = self.mx.get(j)
        if g is None:
            v, e = self.xl[j]
            g = mul_var(self.E(e), v)
            if v in self.lin.piv:
                g = nf_full(g, self.lin)
            self.mx[j] = g
        return g

    def E(self, i):
        g = self.me.get(i)
        if g is None:
            if i not in self.tags:
                raise Fail(f"row {i} used but its combination is not recorded")
            src = self.tags[i]
            if len(src) == 1:                       # a copy: delegate, do not keep a second reference
                s = src[0]
                return self.W(s) if s < self.n_w else self.X(s - self.n_w)
            g = 0
            for s in src:
                g ^= self.W(s) if s < self.n_w else self.X(s - self.n_w)
            self.me[i] = g
        return g


def replay_cascade(hdr, lin_parent, rows_parent, eqs):
    """Rebuild the child of (lin_parent, rows_parent) under eqs.  Returns ('CLOSED', why) or
    ('OPEN', lin_child, rows_child, n_quadratic)."""
    extra = [(int(v, 16), int(r)) for v, r in hdr["extra"]]
    if extra != [(int(v), int(r) & 1) for v, r in eqs]:
        raise Fail("blob hypotheses differ from the split's forms / rhs")
    lin = lin_parent.copy()
    new = []
    try:
        for vm, rhs in extra:
            new += lin.add(vm, rhs)
    except Fail as e:
        if str(e) == "CONTRA":
            return ("CLOSED", "hypotheses inconsistent with the parent's linear facts")
        raise
    if hdr["n_in"] != len(rows_parent):
        raise Fail("blob input size differs from the parent state")
    w_get = rows_parent.__getitem__
    n_expected = len(rows_parent)
    rnd_ctx = None
    for rnd, rr in enumerate(hdr["rounds"]):
        if rr["n_w"] != n_expected:
            raise Fail("round size inconsistent with the previous round")
        subs = [Subst(p, *lin.piv[p]) for p in new]
        rnd_ctx = _Round(rr, w_get, subs, lin.copy())
        if rr["one"] is not None:
            if rnd_ctx.E(rr["one"]) != 1:
                raise Fail("recorded contradiction row is not the constant 1")
            return ("CLOSED", f"0 = 1 derived in round {rnd + 1}")
        new = []
        for i in rr["lin"]:
            try:
                new += lin.add_poly(nf_full(rnd_ctx.E(i), lin))
            except Fail as e:
                if str(e) == "CONTRA":
                    return ("CLOSED", f"linear facts inconsistent in round {rnd + 1}")
                raise
        nxt = rr["next"]
        if nxt is None:
            if rnd + 1 != len(hdr["rounds"]):
                raise Fail("a round without successor is not the last one")
            break
        keep = list(range(nxt["all"])) if isinstance(nxt, dict) else list(nxt)
        w_get = (lambda ctx, kp: (lambda i: ctx.E(kp[i])))(rnd_ctx, keep)
        n_expected = len(keep)
    if hdr["end"]["kind"] != "OPEN" or not hdr.get("clean") or rnd_ctx is None:
        raise Fail(f"cascade record ends as {hdr['end']['kind']} without a contradiction the verifier can rebuild")
    cl, last = hdr["clean"], rnd_ctx
    src, ctags, memo_c, memo_s = cl["src"], cl["tags"], {}, {}

    def S(k):
        g = memo_s.get(k)
        if g is None:
            s = src[k]
            if s[0] == "E":
                g = nf_full(last.E(s[1]), lin)
            elif s[0] == "X":
                g = mul_var(C(s[2]), s[1])
                if s[1] in lin.piv:
                    g = nf_full(g, lin)
            else:
                raise Fail("bad clean source")
            memo_s[k] = g
        return g

    def C(i):
        g = memo_c.get(i)
        if g is None:
            if i not in ctags:
                raise Fail(f"clean row {i} used but not recorded")
            g = 0
            for k in ctags[i]:
                g ^= S(k)
            memo_c[i] = g
        return g

    rows = [C(i) for i in cl["out"]]
    return ("OPEN", lin, rows, hdr["end"]["nq"])


def state_hash(lin, rows, nq):
    h = hashlib.sha256()
    h.update(b"h16-state/1\n")
    for p in sorted(lin.piv):
        v, r = lin.piv[p]
        h.update(f"L {p} {v:x} {r}\n".encode())
    h.update(f"Q {nq} C {len(rows) - nq}\n".encode())
    nb = (NCOLS + 7) // 8
    for g in rows:
        h.update(g.to_bytes(nb, "little"))
    return h.hexdigest()


# --------------------------------------------------------------------------------------------
# XL3 leaves: rebuild the closer's input from the verifier's own quadratic rows.
# --------------------------------------------------------------------------------------------
def xl3_input_bytes(lin, rows, nq):
    f_act = [i for i in range(N) if i not in lin.piv]
    pos = {v: k for k, v in enumerate(f_act)}
    D = len(f_act)
    out = [struct.pack("<2i", D, nq)]
    for g in rows[:nq]:
        if degree(g) > 2:
            raise Fail("XL3 leaf: a quadratic row has degree 3")
        cols = bits_of(g)
        # closer order: pairs (lex), then linear (ascending), then the constant
        order = [c for c in cols if c >= BASE2] + [c for c in cols if 1 <= c < BASE2] + [c for c in cols if c == 0]
        arr = []
        for c in order:
            m = COLMON[c]
            vs = []
            while m:
                lb = m & -m
                v = lb.bit_length() - 1
                if v not in pos:
                    raise Fail("XL3 leaf: row contains an eliminated variable")
                vs.append(pos[v] + 1)
                m ^= lb
            arr.append(vs[0] | (vs[1] << 8) if len(vs) == 2 else (vs[0] if vs else 0))
        out.append(struct.pack("<i", len(arr)))
        if arr:
            out.append(struct.pack(f"<{len(arr)}I", *arr))
    return b"".join(out)


# --------------------------------------------------------------------------------------------
# Tree walk
# --------------------------------------------------------------------------------------------
class Checker:
    def __init__(self, proof_path, check_state_hash=True, quiet=False):
        self.path = proof_path
        self.dir = os.path.dirname(os.path.abspath(proof_path))
        self.proof = json.load(open(proof_path))
        if self.proof.get("format") != "h16-proof-tree/1":
            raise Fail("unknown proof format")
        self.blobdir = os.path.join(self.dir, self.proof["blob_dir"])
        self.check_hash = check_state_hash
        self.quiet = quiet
        self.stats = {"nodes": 0, "closed_by_derivation": 0, "closed_by_xl3": 0, "edges_replayed": 0,
                      "out_of_scope": 0}
        self.scope = []
        import importlib.util
        here = os.path.dirname(os.path.abspath(__file__))
        spec = importlib.util.spec_from_file_location("verify_xl3_witness", os.path.join(here, "verify_xl3_witness.py"))
        self.vx = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.vx)

    def blob(self, sha):
        p = os.path.join(self.blobdir, sha)
        raw = open(p, "rb").read()
        if hashlib.sha256(raw).hexdigest() != sha:
            raise Fail(f"blob {sha[:12]} does not match its SHA-256")
        return raw

    def log(self, *a):
        if not self.quiet:
            print(*a, flush=True)

    def load_axioms(self):
        ax = self.proof["axioms"]
        raw = self.blob(ax["blob"])
        data = zlib.decompress(raw)
        if data[:6] != b"H16A1\n":
            raise Fail("bad axiom blob")
        (hl,) = struct.unpack_from("<I", data, 6)
        hdr = json.loads(data[10:10 + hl].decode())
        lin = Lin()
        for vm, rhs in hdr["linear"]:
            lin.add(int(vm, 16), rhs)
        nb = (NCOLS + 7) // 8
        pos = 10 + hl
        rows = []
        for _ in range(hdr["n_rows"]):
            rows.append(int.from_bytes(data[pos:pos + nb], "little"))
            pos += nb
        if pos != len(data):
            raise Fail("trailing bytes in axiom blob")
        # the axiom rows must be in normal form for their own linear facts
        for g in rows:
            if nf_full(g, lin) != g:
                raise Fail("axiom row not reduced modulo the axiom linear facts")
        return lin, rows, hdr["nq"]

    def walk(self, node, lin, rows, nq, hyps, depth):
        self.stats["nodes"] += 1
        if self.check_hash and node.get("state_sha256"):
            if state_hash(lin, rows, nq) != node["state_sha256"]:
                raise Fail(f"node {node['id']}: rebuilt state differs from the prover's state hash")
        kind = node.get("kind")
        if kind == "XL3_QUAD_DIRECT":
            if len(rows) != nq:
                raise Fail(f"node {node['id']}: XL3 leaf has cubic rows")
            data = xl3_input_bytes(lin, rows, nq)
            if hashlib.sha256(data).hexdigest() != node["xl3_input_sha256"]:
                raise Fail(f"node {node['id']}: XL3 input rebuilt by the verifier differs from the prover's")
            wit = self.blob(node["witness_blob"])
            with tempfile.TemporaryDirectory() as td:
                ip, wp = os.path.join(td, "in.bin"), os.path.join(td, "w.json")
                open(ip, "wb").write(data)
                open(wp, "wb").write(zlib.decompress(wit))
                try:
                    self.vx.verify(ip, wp)
                except self.vx.Fail as e:
                    raise Fail(f"node {node['id']}: XL3 witness rejected: {e}")
            self.stats["closed_by_xl3"] += 1
            self.log(f"{'  ' * depth}node {node['id']}: XL3 witness VERIFIED (D={len(rows) and N - len(lin.piv)}, n_q={nq})")
            return
        if kind != "SPLIT":
            raise Fail(f"node {node['id']}: not closed ({kind}: {node.get('reason')})")
        forms = [int(f, 16) for f in node["forms"]]
        k = len(forms)
        if k > 24:
            raise Fail(f"node {node['id']}: split with k={k} forms is too wide to enumerate")
        ch = node["children"]
        rhs_list = [int(c["rhs"]) for c in ch]
        if len(set(rhs_list)) != len(rhs_list) or any(not 0 <= r < (1 << k) for r in rhs_list):
            raise Fail(f"node {node['id']}: duplicate or out-of-range branch entries")
        killed = self.check_tower(node, lin, rows, forms) if node.get("tower") else set()
        have = set(rhs_list)
        missing = [r for r in range(1 << k) if r not in have and r not in killed]
        if missing:
            raise Fail(f"node {node['id']} ({node['split']}, k={k}): {len(missing)} branches neither refuted "
                       f"by the tower certificate nor present; first {missing[:8]}")
        self.stats["tower_refuted"] = self.stats.get("tower_refuted", 0) + len(killed - have)
        self.log(f"{'  ' * depth}node {node['id']}: {node['split']} k={k} -> {len(ch)} explicit branches"
                 + (f", {len(killed - have)} refuted by tower certificate" if killed else ""))
        for c in sorted(ch, key=lambda c: int(c["rhs"])):
            r = int(c["rhs"])
            eqs = [(forms[i], (r >> i) & 1) for i in range(k)]
            st = c["status"]
            if st == "OUT_OF_SCOPE":
                self.stats["out_of_scope"] += 1
                self.scope.append({"hyps": [(hex(v), b) for v, b in hyps + eqs], "why": c.get("reason")})
                continue
            if st not in ("CLOSED", "NODE"):
                raise Fail(f"node {node['id']} rhs={r}: branch is {st} ({c.get('reason')})")
            hdr = decode_blob(self.blob(c["edge"]))
            self.stats["edges_replayed"] += 1
            res = replay_cascade(hdr, lin, rows, eqs)
            del hdr
            if res[0] == "CLOSED":
                if st != "CLOSED":
                    raise Fail(f"node {node['id']} rhs={r}: derivation closes but entry says {st}")
                self.stats["closed_by_derivation"] += 1
                continue
            if st == "CLOSED":
                raise Fail(f"node {node['id']} rhs={r}: entry says CLOSED but the derivation does not reach 0 = 1")
            _, lin_c, rows_c, nq_c = res
            self.walk(c["node"], lin_c, rows_c, nq_c, hyps + eqs, depth + 1)

    def check_tower(self, node, lin, rows, forms):
        """Each item (w, tau): XOR of rows w must equal NF(tau(F_1(x), .., F_k(x))) exactly; then every
        z with tau(z) = 1 is refuted (under F(x) = z the row combination is the constant 1)."""
        k = len(forms)
        lin_f = [from_cols([1 + i for i in range(N) if (f >> i) & 1]) for f in forms]
        prod_cache = {}

        def poly_of_tau(tau):
            acc = 0
            for t in tau:
                if not 0 <= t < (1 << k) or bin(t).count("1") > 2:
                    raise Fail("tower item: bad tau monomial")
                if t == 0:
                    acc ^= 1
                elif t & (t - 1) == 0:
                    acc ^= lin_f[t.bit_length() - 1]
                else:
                    if t not in prod_cache:
                        a = (t & -t).bit_length() - 1
                        b = (t ^ (1 << a)).bit_length() - 1
                        cols = []
                        for i in bits_of(forms[a]):
                            for j in bits_of(forms[b]):
                                cols.append(1 + i if i == j else MONCOL[(1 << i) | (1 << j)])
                        prod_cache[t] = nf_full(from_cols(cols), lin)
                    acc ^= prod_cache[t]
            return nf_full(acc, lin)

        items = node["tower"]["items"]
        for it in items:
            if not it["w"] or any(not 0 <= i < len(rows) for i in it["w"]) or len(set(it["w"])) != len(it["w"]):
                raise Fail("tower item: bad row indices")
            T = 0
            for i in it["w"]:
                T ^= rows[i]
            if T != poly_of_tau(it["tau"]):
                raise Fail(f"node {node['id']}: tower item is not an identity XOR q_w == tau(F(x))")
        killed = set()
        for z in range(1 << k):
            for it in items:
                if sum(1 for t in it["tau"] if (z & t) == t) & 1:
                    killed.add(z)
                    break
        return killed

    def run(self):
        _build_layout()
        lin, rows, nq = self.load_axioms()
        ax = self.proof["axioms"]
        if self.check_hash and ax.get("state_sha256") and state_hash(lin, rows, nq) != ax["state_sha256"]:
            raise Fail("axiom state hash mismatch")
        self.log(f"axioms: {len(lin.piv)} linear facts, {nq} quadratic + {len(rows) - nq} cubic rows ({ax.get('label')})")
        self.walk(self.proof["root"], lin, rows, nq, [], 0)
        return self.stats, self.scope


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if len(args) != 1:
        sys.exit(__doc__)
    ck = Checker(args[0], check_state_hash="--no-state-hash" not in sys.argv, quiet="--quiet" in sys.argv)
    try:
        stats, scope = ck.run()
    except (Fail, OSError, ValueError, KeyError, TypeError, struct.error, zlib.error) as e:
        print(f"FAIL: {e}")
        sys.exit(1)
    try:
        import resource
        stats["peak_rss_mb"] = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss // 1024
    except Exception:
        pass
    print(f"VERIFIED: every in-scope branch refuted. stats={json.dumps(stats)}")
    if scope:
        print(f"Scope: {len(scope)} branches declared OUT_OF_SCOPE (covered elsewhere); the claim holds on their complement.")
        for s in scope[:20]:
            print(f"  - {s['why']}: {len(s['hyps'])} hypotheses, last {s['hyps'][-1] if s['hyps'] else None}")
    sys.exit(0)


if __name__ == "__main__":
    main()
