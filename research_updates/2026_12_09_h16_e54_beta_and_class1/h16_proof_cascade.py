"""
Certifying replica of SOLVE_STEP9_8BRANCH_CUBIC_DROP.run_branch_cascade.

Same lib9 primitives in the same order (so the returned state is bit-identical to the
original), plus a GF(2) tag per row recording which *sources* of the current round it is the
XOR of.  The derivation record lets an independent verifier rebuild every row of the child
state (and every contradiction) from the parent state + the edge's linear constraints using
only: XOR, multiplication by a variable, and reduction modulo known linear facts.
"""
import ctypes
from pathlib import Path

_HERE = Path(__file__).resolve().parent
_LIBC = None


def _libcert():
    global _LIBC
    if _LIBC is None:
        so = Path("/tmp/libcert9_proof.so")
        if not so.exists():
            import subprocess
            subprocess.run(["gcc", "-O3", "-march=native", "-shared", "-fPIC",
                            str(_HERE / "cert9.c"), "-o", str(so)], check=True)
        lib = ctypes.CDLL(str(so))
        lib.gf2_echelon_insert_tag.argtypes = [
            ctypes.c_void_p, ctypes.c_int, ctypes.c_int, ctypes.c_void_p,
            ctypes.c_int, ctypes.c_void_p, ctypes.c_int]
        lib.gf2_echelon_insert_tag.restype = ctypes.c_int
        _LIBC = lib
    return _LIBC


class _Tags:
    """Row-parallel GF(2) tag matrix (n_rows x n_tw uint64) over at most n_src_max sources."""
    def __init__(self, n_rows, n_src_max):
        self.n_src_max = n_src_max
        self.n_tw = max(1, (n_src_max + 63) // 64)
        self.buf = (ctypes.c_uint64 * (n_rows * self.n_tw))()

    def widened(self, n_rows_used, n_rows, n_src_max):
        """Copy of the first n_rows_used tag rows into a buffer with room for n_src_max sources."""
        t = _Tags(n_rows, max(n_src_max, self.n_src_max))
        for r in range(n_rows_used):
            ctypes.memmove(ctypes.byref(t.buf, r * t.n_tw * 8), ctypes.byref(self.buf, r * self.n_tw * 8), self.n_tw * 8)
        return t

    def set_unit(self, row, src):
        if not 0 <= src < self.n_src_max:
            raise RuntimeError(f"tag source {src} outside the tag width {self.n_src_max}")
        b = row * self.n_tw
        ctypes.memset(ctypes.byref(self.buf, b * 8), 0, self.n_tw * 8)
        self.buf[b + (src >> 6)] = 1 << (src & 63)

    def get(self, row):
        b = row * self.n_tw
        raw = bytes((ctypes.c_uint64 * self.n_tw).from_buffer(self.buf, b * 8))
        return int.from_bytes(raw, "little")


def _ptr(buf, row, n_cw):
    return ctypes.cast(ctypes.byref(buf, row * n_cw * 8), ctypes.POINTER(ctypes.c_uint64))


def run_branch_cascade_cert(s9, lib9, base_buf, base_quad_ids, base_cub_ids, base_lin_pivs,
                            extra_lin_eqs, tbl, max_xl_rounds=4, verify_subst=False):
    """Returns (result_dict, record).  result_dict is identical to s9.run_branch_cascade."""
    lc = _libcert()
    add_linear_rref, row_to_pset = s9.add_linear_rref, s9.row_to_pset
    n = tbl["n"]; n_cw = tbl["n_col_words"]; n_cols = tbl["n_cols"]
    off2, off1, off0 = tbl["off2"], tbl["off1"], tbl["off0"]
    mask64 = (1 << 64) - 1
    rec = {"extra": [(int(v), int(r) & 1) for v, r in extra_lin_eqs], "rounds": [], "end": None}

    lin_pivs = dict(base_lin_pivs)
    new_pivs_to_subst = []
    for vm, rhs in extra_lin_eqs:
        before = set(lin_pivs.keys())
        ok = add_linear_rref(lin_pivs, vm, rhs)
        if not ok:
            rec["end"] = {"kind": "LIN_CONTRA"}
            return {"closed_unsat": True, "closed_by": "linear_contradiction", "rounds": 0}, rec
        for nb in (set(lin_pivs.keys()) - before):
            new_pivs_to_subst.append(nb)

    src_ids = list(base_quad_ids) + list(base_cub_ids)
    n_init = len(src_ids)
    rec["n_in"] = n_init
    max_rows = max(n_init + 4096, 16000)
    work = (ctypes.c_uint64 * (max_rows * n_cw))()
    for idx, rid in enumerate(src_ids):
        ctypes.memmove(_ptr(work, idx, n_cw), _ptr(base_buf, rid, n_cw), n_cw * 8)

    def apply_pivs_in_place(buf_arr, cur_n_rows, piv_bits):
        for p in piv_bits:
            pv, pr = lin_pivs[p]
            m = pv ^ (1 << p)
            lib9.subst_one_linear_var_batch(
                buf_arr, cur_n_rows, n_cw, n, off2, off1, off0,
                tbl["col2_base"], tbl["col3_base"],
                tbl["col_deg"], tbl["col_v0"], tbl["col_v1"], tbl["col_v2"],
                p, m & mask64, m >> 64, pr)

    apply_pivs_in_place(work, n_init, new_pivs_to_subst)

    cur_count = n_init
    total_lin_dropped = 0
    round_logs = []
    for rnd in range(1, max_xl_rounds + 1):
        rr = {"n_w": cur_count, "xl": [], "tags": {}, "lin": [], "one": None, "next": None}
        rec["rounds"].append(rr)
        ech = (ctypes.c_uint64 * (max_rows * n_cw))()
        tg = _Tags(max_rows, cur_count)
        piv_idx = (ctypes.c_int * n_cols)(*([-1] * n_cols))
        e_rows = 0
        d1_rows, d2_rows, d3_rows = [], [], []

        def ins(row):  # `tg` is looked up at call time, so a widened buffer is used once rebound
            return lc.gf2_echelon_insert_tag(ctypes.addressof(ech), row, n_cw, ctypes.addressof(piv_idx),
                                              n_cols, ctypes.addressof(tg.buf), tg.n_tw)

        for r in range(cur_count):
            ctypes.memmove(_ptr(ech, e_rows, n_cw), _ptr(work, r, n_cw), n_cw * 8)
            tg.set_unit(e_rows, r)
            pc = ins(e_rows)
            if pc < 0:
                continue
            if pc == off0:
                rr["tags"][e_rows] = tg.get(e_rows); rr["one"] = e_rows
                rec["end"] = {"kind": "ONE"}
                return {"closed_unsat": True, "closed_by": f"cubic_drop_has_one_round_{rnd}", "rounds": rnd,
                        "round_logs": round_logs, "N_active": n - len(lin_pivs)}, rec
            elif pc >= off1:
                d1_rows.append(e_rows)
            elif pc >= off2:
                d2_rows.append(e_rows)
            else:
                d3_rows.append(e_rows)
            e_rows += 1

        if d1_rows:
            added_bits = []
            for r_id in d1_rows:
                rr["tags"][r_id] = tg.get(r_id); rr["lin"].append(r_id)
                ps = row_to_pset(ech, r_id, tbl)
                vm = 0
                rhs = 1 if (0 in ps) else 0
                for m in ps:
                    if m != 0:
                        vm |= m
                before = set(lin_pivs.keys())
                ok = add_linear_rref(lin_pivs, vm, rhs)
                if not ok:
                    rec["end"] = {"kind": "LIN_CONTRA"}
                    return {"closed_unsat": True, "closed_by": f"linear_cascade_contradiction_round_{rnd}",
                            "rounds": rnd, "round_logs": round_logs, "N_active": n - len(lin_pivs)}, rec
                for nb in (set(lin_pivs.keys()) - before):
                    added_bits.append(nb)
            total_lin_dropped += len(added_bits)
            round_logs.append({"round": rnd, "event": "linear_drop", "new_lin": len(added_bits),
                               "d2": len(d2_rows), "d3": len(d3_rows), "N_active_after": n - len(lin_pivs)})
            keep = d2_rows + d3_rows
            for r_id in keep:
                rr["tags"][r_id] = tg.get(r_id)
            rr["next"] = list(keep)
            for idx, r_id in enumerate(keep):
                ctypes.memmove(_ptr(work, idx, n_cw), _ptr(ech, r_id, n_cw), n_cw * 8)
            cur_count = len(keep)
            if added_bits:
                apply_pivs_in_place(work, cur_count, added_bits)
                if rnd < max_xl_rounds:
                    continue
            # (added_bits empty or last round: falls through to XL on the *current* ech, as the original)

        active_vars = [i for i in range(n) if i not in lin_pivs]
        xl_new_d1, xl_new_d2, xl_new_d3 = [], [], 0
        if d2_rows:
            for qr in d2_rows:
                rr["tags"][qr] = tg.get(qr)
            # every attempted product is a source: widen the tags before the XL pass
            tg = tg.widened(e_rows, max_rows, cur_count + len(d2_rows) * len(active_vars))
            for qr in d2_rows:
                src_ptr = _ptr(ech, qr, n_cw)
                for vi in active_vars:
                    if e_rows >= max_rows - 2:
                        break
                    lib9.mul_deg2_row_by_var(src_ptr, _ptr(ech, e_rows, n_cw), vi, n, off2, off1, off0, n_cw,
                                             tbl["col2_base"], tbl["col3_base"],
                                             tbl["col_deg"], tbl["col_v0"], tbl["col_v1"])
                    tg.set_unit(e_rows, cur_count + len(rr["xl"]))
                    rr["xl"].append((vi, qr))
                    pc = ins(e_rows)
                    if pc < 0:
                        continue
                    if pc == off0:
                        rr["tags"][e_rows] = tg.get(e_rows); rr["one"] = e_rows
                        rec["end"] = {"kind": "ONE"}
                        return {"closed_unsat": True, "closed_by": f"xl_quad_has_one_round_{rnd}", "rounds": rnd,
                                "round_logs": round_logs, "N_active": n - len(lin_pivs)}, rec
                    elif pc >= off1:
                        xl_new_d1.append(e_rows)
                    elif pc >= off2:
                        xl_new_d2.append(e_rows)
                    else:
                        xl_new_d3 += 1
                    e_rows += 1

        round_logs.append({"round": rnd, "event": "quad_xl_pass", "d2_before_xl": len(d2_rows),
                           "d3_before_xl": len(d3_rows), "xl_new_d1": len(xl_new_d1),
                           "xl_new_d2": len(xl_new_d2), "xl_new_d3": xl_new_d3, "N_active": len(active_vars)})

        if (xl_new_d1 or xl_new_d2) and rnd < max_xl_rounds:
            for idx in range(e_rows):
                rr["tags"][idx] = tg.get(idx)
            rr["next"] = list(range(e_rows))
            for idx in range(e_rows):
                ctypes.memmove(_ptr(work, idx, n_cw), _ptr(ech, idx, n_cw), n_cw * 8)
            cur_count = e_rows
            continue

        # ---- fixpoint: clean rebuild ----
        for r_id in d2_rows + d3_rows:
            rr["tags"][r_id] = tg.get(r_id)
        cl = {"src": [], "tags": {}, "out": None}
        rec["clean"] = cl
        clean = (ctypes.c_uint64 * (max_rows * n_cw))()
        ctg = _Tags(max_rows, len(d2_rows) * (1 + len(active_vars)) + len(d3_rows))
        cpiv = (ctypes.c_int * n_cols)(*([-1] * n_cols))

        def cins(row):
            return lc.gf2_echelon_insert_tag(ctypes.addressof(clean), row, n_cw, ctypes.addressof(cpiv),
                                              n_cols, ctypes.addressof(ctg.buf), ctg.n_tw)
        c_rows = 0
        final_quad_ids = []
        for qr in d2_rows:
            ctypes.memmove(_ptr(clean, c_rows, n_cw), _ptr(ech, qr, n_cw), n_cw * 8)
            ctg.set_unit(c_rows, len(cl["src"])); cl["src"].append(("E", qr))
            pc = cins(c_rows)
            if pc >= off2 and pc < off1:
                final_quad_ids.append(c_rows)
                c_rows += 1
        for qr in list(final_quad_ids):
            cl["tags"][qr] = ctg.get(qr)
            src_ptr = _ptr(clean, qr, n_cw)
            for vi in active_vars:
                if c_rows >= max_rows - 2:
                    break
                lib9.mul_deg2_row_by_var(src_ptr, _ptr(clean, c_rows, n_cw), vi, n, off2, off1, off0, n_cw,
                                         tbl["col2_base"], tbl["col3_base"],
                                         tbl["col_deg"], tbl["col_v0"], tbl["col_v1"])
                ctg.set_unit(c_rows, len(cl["src"])); cl["src"].append(("X", vi, qr))
                pc = cins(c_rows)
                if pc >= 0:
                    c_rows += 1
        final_genuine_cub_ids = []
        for cr in d3_rows:
            if c_rows >= max_rows - 2:
                break
            ctypes.memmove(_ptr(clean, c_rows, n_cw), _ptr(ech, cr, n_cw), n_cw * 8)
            ctg.set_unit(c_rows, len(cl["src"])); cl["src"].append(("E", cr))
            pc = cins(c_rows)
            if pc >= 0 and pc < off2:
                final_genuine_cub_ids.append(c_rows)
                c_rows += 1
        for r in final_quad_ids + final_genuine_cub_ids:
            cl["tags"][r] = ctg.get(r)
        cl["out"] = final_quad_ids + final_genuine_cub_ids
        rec["end"] = {"kind": "OPEN", "nq": len(final_quad_ids), "nc": len(final_genuine_cub_ids)}
        return {"closed_unsat": False, "rounds": rnd, "N_active": len(active_vars),
                "n_quad_surviving": len(final_quad_ids), "n_genuine_cubics": len(final_genuine_cub_ids),
                "total_lin_dropped": total_lin_dropped, "round_logs": round_logs, "_buf": clean,
                "_quad_ids": final_quad_ids, "_cub_ids": final_genuine_cub_ids, "_lin_pivs": lin_pivs}, rec

    rec["end"] = {"kind": "MAXROUNDS"}
    return {"closed_unsat": False, "rounds": max_xl_rounds, "round_logs": round_logs,
            "note": "max_xl_rounds_reached"}, rec
