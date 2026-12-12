"""
h16_proof_recorder.py -- prover side of `--emit-proof` (format h16-proof-tree/1).

Used only when a closer is started with --emit-proof; nothing here is imported otherwise.

What is recorded
  * axioms: the starting system (linear facts + rows) in the verifier's monomial layout;
  * every split as k linear forms over the 111 native coordinates with one entry per right-hand
    side in F2^k (CLOSED / NODE / OUT_OF_SCOPE / OPEN);
  * every edge as a cascade derivation blob (h16_proof_cascade record): the exact XOR / x_v * row /
    linear-fact steps that rebuild the child state or the contradiction from the parent state;
  * every XL3_QUAD_DIRECT leaf as the closer's --emit-witness JSON (checked here with
    verify_xl3_witness before it is written) plus the SHA-256 of the input it was run on.
Blobs live in <proof>.blobs/<sha256>; proof.json references them.
"""
import hashlib
import json
import os
import struct
import zlib
from pathlib import Path

import numpy as np

import h16_proof_cascade as pcas

N = 111
BASE2 = 1 + N
BASE3 = BASE2 + N * (N - 1) // 2
NCOLS = BASE3 + N * (N - 1) * (N - 2) // 6


# ------------------------------------------------------------------------------------------------
# lib9 row layout -> verifier layout (const, linear, pairs lex, triples lex)
# ------------------------------------------------------------------------------------------------
_PERM = None


def _perm(tbl):
    """Index array: verifier column c  <-  lib9 column _PERM[c]."""
    global _PERM
    if _PERM is None:
        off2, off1, off0 = tbl["off2"], tbl["off1"], tbl["off0"]
        _PERM = np.concatenate([
            np.array([off0]), np.arange(off1, off0), np.arange(off2, off1), np.arange(0, off2)
        ]).astype(np.int64)
        assert _PERM.size == NCOLS
    return _PERM


def rows_to_polys(buf, row_ids, tbl):
    """lib9 rows -> list of verifier-layout ints."""
    if not row_ids:
        return []
    n_cw = tbl["n_col_words"]
    arr = np.ctypeslib.as_array(buf)
    mat = np.stack([arr[r * n_cw:(r + 1) * n_cw] for r in row_ids]).astype("<u8")
    bits = np.unpackbits(mat.view(np.uint8), axis=1, bitorder="little")[:, :tbl["n_cols"]]
    out_bits = bits[:, _perm(tbl)]
    packed = np.packbits(out_bits, axis=1, bitorder="little")
    return [int.from_bytes(packed[i].tobytes(), "little") for i in range(packed.shape[0])]


def state_hash(lin_pivs, polys, nq):
    h = hashlib.sha256()
    h.update(b"h16-state/1\n")
    for p in sorted(lin_pivs):
        v, r = lin_pivs[p]
        h.update(f"L {p} {v:x} {r}\n".encode())
    h.update(f"Q {nq} C {len(polys) - nq}\n".encode())
    nb = (NCOLS + 7) // 8
    for g in polys:
        h.update(g.to_bytes(nb, "little"))
    return h.hexdigest()


# ------------------------------------------------------------------------------------------------
# blob encoding
# ------------------------------------------------------------------------------------------------
def _uvarint(x, out):
    while x >= 0x80:
        out.append((x & 0x7F) | 0x80)
        x >>= 7
    out.append(x)


def _enc_tag(tag, n_src, out):
    """kind byte (0 dense bitset, 1 sparse delta-varints), uvarint payload length, payload."""
    nb = (n_src + 7) // 8
    pc = tag.bit_count()
    if pc * 2 >= nb:                       # dense
        out.append(0)
        _uvarint(nb, out)
        out += tag.to_bytes(nb, "little")
        return
    pl = bytearray()
    _uvarint(pc, pl)
    s = bin(tag)[:1:-1]
    prev, i = -1, s.find("1")
    while i >= 0:
        _uvarint(i - prev - 1, pl)
        prev = i
        i = s.find("1", i + 1)
    out.append(1)
    _uvarint(len(pl), out)
    out += pl


def encode_cascade(rec):
    hdr = {"extra": [[f"{v:x}", r] for v, r in rec["extra"]], "n_in": rec.get("n_in", 0),
           "end": rec["end"], "rounds": []}
    body = bytearray()
    for rr in rec["rounds"]:
        rows = sorted(rr["tags"])
        nxt = rr["next"]
        nxt_enc = {"all": len(nxt)} if (nxt is not None and nxt == list(range(len(nxt)))) else nxt
        hdr["rounds"].append({"n_w": rr["n_w"], "xl": [list(x) for x in rr["xl"]], "tag_rows": rows,
                              "lin": rr["lin"], "one": rr["one"], "next": nxt_enc})
        n_src = rr["n_w"] + len(rr["xl"])
        for r in rows:
            _enc_tag(rr["tags"][r], n_src, body)
    cl = rec.get("clean")
    if cl:
        rows = sorted(cl["tags"])
        hdr["clean"] = {"src": [list(s) for s in cl["src"]], "tag_rows": rows, "out": cl["out"]}
        for r in rows:
            _enc_tag(cl["tags"][r], len(cl["src"]), body)
    hj = json.dumps(hdr, separators=(",", ":")).encode()
    return zlib.compress(b"H16C2\n" + struct.pack("<I", len(hj)) + hj + bytes(body), 6)


def encode_axioms(lin_pivs, polys, nq, label):
    hdr = {"label": label, "linear": [[f"{v:x}", r] for _, (v, r) in sorted(lin_pivs.items())],
           "n_rows": len(polys), "nq": nq}
    hj = json.dumps(hdr, separators=(",", ":")).encode()
    nb = (NCOLS + 7) // 8
    return zlib.compress(b"H16A1\n" + struct.pack("<I", len(hj)) + hj + b"".join(g.to_bytes(nb, "little") for g in polys), 6)


# ------------------------------------------------------------------------------------------------
# recorder
# ------------------------------------------------------------------------------------------------
class ProofRecorder:
    """Tree builder.  A state's tree node travels in the state dict (key _proof_node)."""

    def __init__(self, path, s9, lib9, tbl, state_hashes=True):
        self.path = Path(path)
        self.blob_dir = Path(str(self.path) + ".blobs")
        self.blob_dir.mkdir(parents=True, exist_ok=True)
        self.s9, self.lib9, self.tbl = s9, lib9, tbl
        self.state_hashes = state_hashes
        self.next_id = 0
        self.root = None
        self.axioms = None
        self.meta = {}
        self.n_blob_bytes = 0

    # ---- blobs ----
    def put_blob(self, raw):
        sha = hashlib.sha256(raw).hexdigest()
        p = self.blob_dir / sha
        if not p.exists():
            p.write_bytes(raw)
            self.n_blob_bytes += len(raw)
        return sha

    # ---- nodes ----
    def _new_node(self, sr):
        node = {"id": self.next_id, "kind": "PENDING"}
        self.next_id += 1
        if self.state_hashes and not sr.get("closed_unsat"):
            ids = list(sr["_quad_ids"]) + list(sr["_cub_ids"])
            node["state_sha256"] = state_hash(sr["_lin_pivs"], rows_to_polys(sr["_buf"], ids, self.tbl),
                                              len(sr["_quad_ids"]))
        node["sig"] = {"dim": N - len(sr["_lin_pivs"]), "quads": len(sr["_quad_ids"]), "cubs": len(sr["_cub_ids"])}
        sr["_proof_node"] = node
        return node

    @staticmethod
    def node_of(sr):
        return sr.get("_proof_node")

    def set_axioms(self, sr, label):
        ids = list(sr["_quad_ids"]) + list(sr["_cub_ids"])
        polys = rows_to_polys(sr["_buf"], ids, self.tbl)
        nq = len(sr["_quad_ids"])
        sha = self.put_blob(encode_axioms(sr["_lin_pivs"], polys, nq, label))
        self.axioms = {"label": label, "blob": sha, "state_sha256": state_hash(sr["_lin_pivs"], polys, nq)}
        self.root = self._new_node(sr)
        return self.root

    # ---- cascades ----
    def cascade(self, lib9, base_buf, qids, cids, lin_pivs, eqs, tbl, max_xl_rounds=80):
        res, rec = pcas.run_branch_cascade_cert(self.s9, lib9, base_buf, qids, cids, lin_pivs, eqs, tbl,
                                                max_xl_rounds=max_xl_rounds)
        res["_proof_rec"] = rec                      # travels with the state, freed with it
        res["_proof_parent"] = id(base_buf)
        return res

    # ---- splits ----
    def begin_split(self, sr, split_type, forms, info=None):
        node = self.node_of(sr)
        if node is None:
            raise RuntimeError("emit-proof: split on a state that is not part of the tree")
        node["kind"] = "SPLIT"
        node["split"] = split_type
        node["forms"] = [f"{int(f):x}" for f in forms]
        node["children"] = []
        node["_forms_int"] = [int(f) for f in forms]
        if info:
            node["info"] = info
        return node

    def attach(self, sr_parent, rhs, sr_child):
        """Link the child state produced by cascade(...) as branch `rhs` of the parent's split."""
        node = self.node_of(sr_parent)
        rec = sr_child.pop("_proof_rec", None)
        if rec is None:
            raise RuntimeError("emit-proof: child state was not produced by the certifying cascade")
        pbuf, eqs = sr_child.get("_proof_parent"), rec["extra"]
        k = len(node["_forms_int"])
        want = [(node["_forms_int"][i], (rhs >> i) & 1) for i in range(k)]
        if pbuf != id(sr_parent["_buf"]) or eqs != want:
            raise RuntimeError("emit-proof: child hypotheses do not match the split's forms / rhs")
        entry = {"rhs": int(rhs), "edge": self.put_blob(encode_cascade(rec))}
        if sr_child["closed_unsat"]:
            entry["status"] = "CLOSED"
            entry["closed_by"] = sr_child.get("closed_by")
        else:
            entry["status"] = "NODE"
            entry["node"] = self._new_node(sr_child)
        node["children"].append(entry)
        return entry

    def mark_branch(self, sr_parent, rhs, status, reason):
        node = self.node_of(sr_parent)
        node["children"].append({"rhs": int(rhs), "status": status, "reason": reason})

    def tower_cert(self, sr, forms):
        """Certificate for the right-hand sides a Z_k split never visits.  Computes a basis of
        span(node quadratics) ∩ {tau(F(x)) : tau quadratic in k variables} by exact elimination;
        each element gives (w, tau) with XOR_{i in w} q_i == tau(F(x)) as polynomials, so every z with
        tau(z) = 1 is refuted by 0 = 1.  Returns the set of refuted z."""
        import verify_h16_proof_tree as V
        V._build_layout()
        node = self.node_of(sr)
        k = len(forms)
        q = rows_to_polys(sr["_buf"], list(sr["_quad_ids"]), self.tbl)
        lin = V.Lin(sr["_lin_pivs"])
        lin_f = [V.from_cols([1 + i for i in range(N) if (f >> i) & 1]) for f in forms]
        taus = [0] + [1 << a for a in range(k)] + [(1 << a) | (1 << b) for a in range(k) for b in range(a + 1, k)]
        def prod(a, b):
            fa, fb = forms[a], forms[b]
            cols = []
            for i in range(N):
                if (fa >> i) & 1:
                    for j in range(N):
                        if (fb >> j) & 1:
                            cols.append(1 + i if i == j else V.MONCOL[(1 << i) | (1 << j)])
            return V.from_cols(cols)
        U = []
        for t in taus:
            if t == 0:
                U.append(1)
            elif t.bit_count() == 1:
                U.append(lin_f[t.bit_length() - 1])
            else:
                a = (t & -t).bit_length() - 1
                b = (t ^ (1 << a)).bit_length() - 1
                U.append(V.nf_full(prod(a, b), lin))
        nq = len(q)
        piv = {}
        items = []
        for idx, g in enumerate(q + U):
            tag = 1 << idx
            while g:
                hb = g.bit_length() - 1
                if hb not in piv:
                    piv[hb] = (g, tag)
                    break
                pg, pt = piv[hb]
                g ^= pg
                tag ^= pt
            if g == 0:
                w = [i for i in range(nq) if (tag >> i) & 1]
                tau = [taus[m] for m in range(len(taus)) if (tag >> (nq + m)) & 1]
                if w:
                    items.append({"w": w, "tau": tau})
        killed = set()
        for z in range(1 << k):
            for it in items:
                if sum(1 for t in it["tau"] if (z & t) == t) & 1:
                    killed.add(z)
                    break
        node["tower"] = {"items": items, "n_refuted": len(killed)}
        return killed

    def complete_split(self, sr_parent, lib9, tbl, out_of_scope=None, reason_missing="NOT_ENUMERATED", skip=None):
        """Fill every right-hand side not yet present: rhs in out_of_scope are declared OUT_OF_SCOPE,
        all others get a certifying cascade from the parent (must close, else the entry is OPEN)."""
        node = self.node_of(sr_parent)
        k = len(node["_forms_int"])
        have = {c["rhs"] for c in node["children"]}
        oos = out_of_scope or {}
        skip = skip or set()
        n_closed = n_open = 0
        for r in range(1 << k):
            if r in have or r in skip:
                continue
            if r in oos:
                self.mark_branch(sr_parent, r, "OUT_OF_SCOPE", oos[r])
                continue
            eqs = [(node["_forms_int"][i], (r >> i) & 1) for i in range(k)]
            res = self.cascade(lib9, sr_parent["_buf"], sr_parent["_quad_ids"], sr_parent["_cub_ids"],
                               sr_parent["_lin_pivs"], eqs, tbl)
            if res["closed_unsat"]:
                self.attach(sr_parent, r, res)
                node["children"][-1]["why"] = reason_missing
                n_closed += 1
            else:
                self.mark_branch(sr_parent, r, "OPEN", f"{reason_missing}: cascade does not close")
                n_open += 1
            del res
        return n_closed, n_open

    # ---- leaves ----
    def leaf_xl3(self, sr, input_bytes, witness_bytes, verify_mod):
        node = self.node_of(sr)
        import tempfile
        with tempfile.TemporaryDirectory() as td:
            ip, wp = os.path.join(td, "in.bin"), os.path.join(td, "w.json")
            Path(ip).write_bytes(input_bytes)
            Path(wp).write_bytes(witness_bytes)
            verify_mod.verify(ip, wp)          # raises on a bad witness
        node["kind"] = "XL3_QUAD_DIRECT"
        node["xl3_input_sha256"] = hashlib.sha256(input_bytes).hexdigest()
        node["witness_blob"] = self.put_blob(zlib.compress(witness_bytes, 6))

    def mark_open(self, sr, reason):
        node = self.node_of(sr)
        if node is not None and node["kind"] == "PENDING":
            node["kind"] = "OPEN"
            node["reason"] = reason

    # ---- output ----
    def write(self, extra_meta=None):
        def clean(n):
            n = {k: v for k, v in n.items() if not k.startswith("_")}
            if "children" in n:
                n["children"] = [{**c, "node": clean(c["node"])} if "node" in c else c for c in n["children"]]
            return n
        out = {"format": "h16-proof-tree/1", "blob_dir": self.blob_dir.name, "axioms": self.axioms,
               "meta": {**self.meta, **(extra_meta or {})}, "root": clean(self.root)}
        self.path.write_text(json.dumps(out, indent=1), encoding="utf-8")
        return out
