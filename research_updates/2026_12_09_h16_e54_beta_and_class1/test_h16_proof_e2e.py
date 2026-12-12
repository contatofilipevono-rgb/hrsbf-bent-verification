#!/usr/bin/env python3
"""End-to-end test of --emit-proof on a real B0_11 e=3 gamma subtree.

Path (Gen 79 / Gen 93 tags): eps=0 -> Z_8 root idx 0 -> D2 root idx 0 -> D3 root r0 -> D4 root r3
i.e. node `e3g_e0_z0_r0_r0_r3` (depth 5), which Gen 79 closes with 2 s9_direct + 3 XL3_QUAD leaves.

  A: ORIGINAL closer (git HEAD copy, passed with --orig)        -> ckpt_A.json, log A
  B: patched closer, proof OFF                                   -> ckpt_B.json, log B
  C: patched closer, proof ON (prefix + subtree recorded)        -> ckpt_C.json, log C, proof.json
then  verify_h16_proof_tree.py proof.json  and three tamper tests (must all FAIL).

Usage: python3 test_h16_proof_e2e.py --orig <path to unpatched alphaevolve_gen67_fast_class1_closer.py> [--out DIR]
"""
import argparse
import ctypes
import importlib.util
import io
import json
import os
import re
import shutil
import subprocess
import sys
import time
import zlib
from contextlib import redirect_stdout
from pathlib import Path

import numpy as np

_HERE = Path(__file__).resolve().parent
_REPO_ROOT = _HERE.parent.parent
sys.path[:0] = [str(_HERE), str(_REPO_ROOT / "research_updates" / "2026_12_09_h16_gen40_b111_pilot"),
                str(_REPO_ROOT / "research_updates" / "2026_11_17_h16_c99_carbon_hard"),
                str(_REPO_ROOT / "research_updates" / "2026_11_24_h16_diagonal_orbits"), "/tmp"]
if not hasattr(np, "bitwise_count"):
    _L = np.array([bin(i).count("1") for i in range(256)], dtype=np.uint8)
    np.bitwise_count = lambda a: _L[np.ascontiguousarray(a).view(np.uint8).reshape(a.shape + (a.dtype.itemsize,))].sum(axis=-1, dtype=np.uint8)

import verify_gen29_m9 as h
import audit_profile_and_overlap as apo
import SOLVE_B111_B011_POISSON_ALGEBRA as spois
import alphaevolve_gen28_fast_close_e54 as engine
import alphaevolve_gen44_rk2_l3_close as g44
import alphaevolve_gen67_fast_class1_closer as g67
import alphaevolve_gen71_e29_rank1_close as g71
import alphaevolve_gen73_e61_beta_shatter_probe as g73

PATH = [("eps", 0), ("Z8", 0), ("D2", 0), ("D3", 0), ("D4", 3)]   # idx for Z8/D2, root value for D3/D4


def compact(sr, tbl):
    """Copy the active rows into a small buffer (the 456 MB work buffers are released)."""
    n_cw = tbl["n_col_words"]
    ids = list(sr["_quad_ids"]) + list(sr["_cub_ids"])
    buf = (ctypes.c_uint64 * max(1, len(ids) * n_cw))()
    for k, r in enumerate(ids):
        ctypes.memmove(ctypes.byref(buf, k * n_cw * 8), ctypes.byref(sr["_buf"], r * n_cw * 8), n_cw * 8)
    out = {"closed_unsat": False, "_buf": buf, "_quad_ids": list(range(len(sr["_quad_ids"]))),
           "_cub_ids": list(range(len(sr["_quad_ids"]), len(ids))), "_lin_pivs": dict(sr["_lin_pivs"])}
    if "_proof_node" in sr:
        out["_proof_node"] = sr["_proof_node"]
    return out


def build_prefix(mod, lib9, tbl, lib_fast, sr_3g, alpha, proof):
    """Returns the depth-5 state; with proof=True every step is recorded through mod's recorder."""
    PR = mod._PROOF if proof else None
    sr = sr_3g
    if PR is not None:
        PR.begin_split(sr, "ALPHA-CUT", [alpha])
    child = mod._cascade(lib9, sr["_buf"], sr["_quad_ids"], sr["_cub_ids"], sr["_lin_pivs"], [(alpha, 0)], tbl)
    if PR is not None:
        PR.attach(sr, 0, child)
        PR.complete_split(sr, lib9, tbl, out_of_scope={1: "test: eps=1 not in this run"})
    sr = compact(child, tbl)
    del child
    for lvl, sel in PATH[1:]:
        _, bt = g44.pick_best_branching_subtower(sr, tbl, lib_fast)
        root = bt["roots"][sel] if lvl in ("Z8", "D2") else sel
        assert root in bt["roots"], (lvl, root)
        eqs = engine.point_to_extra_lin_eqs(root, bt["z_dim"], bt["P_proj"], bt["f_act"])
        if PR is not None:
            killed = mod.proof_driver_split(sr, bt, f"test-{lvl}")
        child = mod._cascade(lib9, sr["_buf"], sr["_quad_ids"], sr["_cub_ids"], sr["_lin_pivs"], eqs, tbl)
        if PR is not None:
            PR.attach(sr, root, child)
            mod.proof_driver_close(sr, bt, killed, [root], f"test-{lvl}", lib9, tbl)
        assert not child["closed_unsat"]
        print(f"  [prefix {lvl}: root {root} of Z_{bt['z_dim']} ({bt['n_roots']} roots)] sig="
              f"dim={111 - len(child['_lin_pivs'])} q={len(child['_quad_ids'])} c={len(child['_cub_ids'])}", flush=True)
        sr = compact(child, tbl)
        del child
    return sr


def run_subtree(mod, sr5, env, libs, lib_fast, cpp_bin, ckpt):
    buf = io.StringIO()
    t = time.perf_counter()
    with redirect_stdout(buf):
        res = mod.recurse_close_fast("e3g_e0_z0_r0_r0_r3", sr5, env, libs, lib_fast, cpp_bin, workers=1,
                                     deadline=time.perf_counter() + 7200, depth=5, max_depth=24, ckpt_path=ckpt)
    dt = time.perf_counter() - t
    log = buf.getvalue()
    sys.stdout.write(log)
    return res, log, dt


def norm_log(s):
    s = re.sub(r"in [0-9.]+s", "in <t>s", s)
    s = re.sub(r"\([0-9.]+s\)", "(<t>s)", s)
    s = re.sub(r"/tmp/\S+", "<tmp>", s)
    return s


def norm_ckpt(p):
    d = json.loads(Path(p).read_text())
    def strip(x):
        if isinstance(x, dict):
            return {k: strip(v) for k, v in x.items() if k not in ("time_s",)}
        if isinstance(x, list):
            return [strip(v) for v in x]
        return x
    return strip(d)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--orig", required=True)
    ap.add_argument("--out", default="h16_proof_e2e_out")
    args = ap.parse_args()
    out = Path(args.out).resolve()
    out.mkdir(exist_ok=True)
    os.chdir(out)
    t0 = time.perf_counter()

    # original module, loaded under another name from a copy placed next to this file
    orig_copy = _HERE / "_orig_gen67_for_test.py"
    shutil.copy(args.orig, orig_copy)
    spec = importlib.util.spec_from_file_location("g67_orig", orig_copy)
    g67o = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(g67o)
    orig_copy.unlink()
    if not hasattr(g67o, "_cascade"):           # the unpatched closer has no wrapper: give the prefix one
        g67o._cascade = lambda *a, **k: spois.s9.run_branch_cascade(*a, max_xl_rounds=80, verify_subst=False)

    cb_bin = Path(f"/tmp/change_basis_e2e_{os.getpid()}")
    cpp_bin = Path(f"/tmp/amortized_macaulay_e2e_{os.getpid()}")
    subprocess.run(["g++", "-O3", "-march=native", str(_HERE / "change_basis.cpp"), "-o", str(cb_bin)], check=True)
    subprocess.run(["g++", "-O3", "-march=native", "-fopenmp", str(_HERE / "amortized_macaulay_fast.cpp"), "-o", str(cpp_bin)], check=True)
    s60 = spois.s60c
    libs = spois.compile_c_libs()
    lib9 = libs[1]
    lib_fast = engine.compile_fast_c_lib()
    beta_rows, gamma_rows, _ = apo.profiles()
    env0 = spois.build_cell_root_sound("B0_11", libs)
    tbl = env0["tbl"]
    sr_L0, _ = s60.inject_psets_into_s9(env0["root"], [engine.L_B011_PSET], lib9, tbl)
    env = {**env0, "root": sr_L0}
    cb0, orig0 = env0["cb111"], env0["origin111"]
    ell0_mask = h.mask([1, 9, 15, 28])
    ps_ell0 = {1 << i for i, v in enumerate(cb0) if (v & ell0_mask).bit_count() & 1} | ({0} if (orig0 & ell0_mask).bit_count() & 1 else set())
    sr_3g = compact(g71.build_b011_leaf(3, "gamma", env, libs, ps_ell0, beta_rows, gamma_rows), tbl)
    alpha = g73.extract_first_rk1_alpha_s9(sr_3g, tbl, cb_bin)
    print(f"[setup] sr_3g built, alpha={hex(alpha)} ({time.perf_counter() - t0:.1f}s)", flush=True)

    report = {}
    # ---- A: original ----
    sr5 = build_prefix(g67o, lib9, tbl, lib_fast, sr_3g, alpha, proof=False)
    resA, logA, dtA = run_subtree(g67o, sr5, env, libs, lib_fast, cpp_bin, "ckpt_A.json")
    del sr5
    # ---- B: patched, proof off ----
    assert g67._PROOF is None
    sr5 = build_prefix(g67, lib9, tbl, lib_fast, sr_3g, alpha, proof=False)
    resB, logB, dtB = run_subtree(g67, sr5, env, libs, lib_fast, cpp_bin, "ckpt_B.json")
    del sr5
    # ---- C: patched, proof on ----
    PR = g67.enable_proof(str(out / "proof.json"), lib9, tbl)
    PR.set_axioms(sr_3g, "B0_11 e=3 gamma leaf (L_B011, a14 fiber e=3, ell0, mod32 gamma, Poisson (0,64))")
    PR.meta.update({"driver": "test_h16_proof_e2e", "path": PATH})
    tC = time.perf_counter()
    sr5 = build_prefix(g67, lib9, tbl, lib_fast, sr_3g, alpha, proof=True)
    resC, logC, dtC = run_subtree(g67, sr5, env, libs, lib_fast, cpp_bin, "ckpt_C.json")
    PR.write({"subtree_s": round(dtC, 2)})
    dtC_all = time.perf_counter() - tC
    g67._PROOF = None

    for nm, lg in (("A", logA), ("B", logB), ("C", logC)):
        Path(f"log_{nm}.txt").write_text(lg)
    report["results"] = {"A": resA.get("reason"), "B": resB.get("reason"), "C": resC.get("reason")}
    report["subtree_seconds"] = {"A": round(dtA, 1), "B": round(dtB, 1), "C": round(dtC, 1), "C_with_prefix": round(dtC_all, 1)}
    report["log_A_eq_B"] = norm_log(logA) == norm_log(logB)
    report["log_B_eq_C"] = norm_log(logB) == norm_log(logC)
    report["ckpt_A_eq_B_bytes"] = Path("ckpt_A.json").read_bytes() == Path("ckpt_B.json").read_bytes()
    report["ckpt_A_eq_B_mod_time"] = norm_ckpt("ckpt_A.json") == norm_ckpt("ckpt_B.json")
    report["ckpt_B_eq_C_mod_time"] = norm_ckpt("ckpt_B.json") == norm_ckpt("ckpt_C.json")
    report["proof_blob_bytes"] = PR.n_blob_bytes
    print(json.dumps(report, indent=1), flush=True)

    # ---- independent verification (fresh process) ----
    ver = [sys.executable, "-I", str(_HERE / "verify_h16_proof_tree.py"), str(out / "proof.json")]
    t = time.perf_counter()
    pv = subprocess.run(ver, capture_output=True, text=True)
    report["verify_exit"] = pv.returncode
    report["verify_seconds"] = round(time.perf_counter() - t, 1)
    report["verify_tail"] = pv.stdout.strip().splitlines()[-3:]
    Path("verify_log.txt").write_text(pv.stdout + pv.stderr)

    # ---- tamper tests: each must be rejected ----
    proof = json.loads(Path("proof.json").read_text())
    blobs = out / proof["blob_dir"]
    tampers = {}

    def first(node, pred):
        if pred(node):
            return node
        for c in node.get("children", []):
            if "node" in c:
                r = first(c["node"], pred)
                if r:
                    return r
        return None

    def run_tampered(name, pdict):
        tp = out / f"tamper_{name}.json"
        tp.write_text(json.dumps(pdict))
        r = subprocess.run([sys.executable, "-I", str(_HERE / "verify_h16_proof_tree.py"), str(tp), "--quiet"],
                           capture_output=True, text=True)
        tampers[name] = {"exit": r.returncode, "msg": r.stdout.strip().splitlines()[-1] if r.stdout.strip() else r.stderr[-200:]}

    # (1) coverage: delete the root split's OUT_OF_SCOPE entry (eps=1) -> branch 1 of ALPHA-CUT uncovered
    p1 = json.loads(json.dumps(proof))
    p1["root"]["children"] = [c for c in p1["root"]["children"] if c["status"] != "OUT_OF_SCOPE"]
    run_tampered("drop_branch", p1)
    # (2) mark an OPEN-able branch as OUT_OF_SCOPE is allowed by design, so instead: change one
    #     form of a split (hypotheses no longer match the recorded derivation)
    p2 = json.loads(json.dumps(proof))
    n2 = first(p2["root"], lambda n: n.get("kind") == "SPLIT" and n.get("info", {}).get("driver") is None)
    if n2 is not None:
        f0 = int(n2["forms"][0], 16)
        n2["forms"][0] = f"{f0 ^ (1 << ((f0 & -f0).bit_length())) :x}"
        run_tampered("change_form", p2)
    # (3) corrupt an XL3 witness: drop one row from its final support (re-hash as a new blob)
    p3 = json.loads(json.dumps(proof))
    n3 = first(p3["root"], lambda n: n.get("kind") == "XL3_QUAD_DIRECT")
    if n3 is not None:
        import hashlib
        w = json.loads(zlib.decompress((blobs / n3["witness_blob"]).read_bytes()))
        w["final"] = w["final"][1:]
        raw = zlib.compress(json.dumps(w).encode())
        sha = hashlib.sha256(raw).hexdigest()
        (blobs / sha).write_bytes(raw)
        n3["witness_blob"] = sha
        run_tampered("xl3_witness", p3)
    # (4) flip one byte inside a cascade blob (its SHA-256 no longer matches)
    p4 = json.loads(json.dumps(proof))
    n4 = first(p4["root"], lambda n: n.get("kind") == "SPLIT" and any("edge" in c for c in n["children"]))
    if n4 is not None:
        sha = next(c["edge"] for c in n4["children"] if "edge" in c)
        data = bytearray((blobs / sha).read_bytes())
        data[len(data) // 2] ^= 1
        bad = blobs / ("bad_" + sha)
        bad.write_bytes(bytes(data))
        for c in n4["children"]:
            if c.get("edge") == sha:
                c["edge"] = "bad_" + sha
        run_tampered("blob_bitflip", p4)
    report["tamper"] = tampers
    report["total_s"] = round(time.perf_counter() - t0, 1)
    Path("e2e_report.json").write_text(json.dumps(report, indent=1))
    print(json.dumps(report, indent=1), flush=True)
    ok = (report["verify_exit"] == 0 and report["log_A_eq_B"] and report["log_B_eq_C"]
          and report["ckpt_A_eq_B_mod_time"] and report["ckpt_B_eq_C_mod_time"]
          and tampers and all(v["exit"] != 0 for v in tampers.values()))
    print("E2E", "ALL PASS" if ok else "FAILED", flush=True)
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
