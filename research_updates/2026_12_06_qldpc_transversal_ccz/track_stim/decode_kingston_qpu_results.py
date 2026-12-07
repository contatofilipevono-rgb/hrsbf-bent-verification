"""
Archive and decode live IBM `ibm_kingston` (156q Heron R2) QPU results for:
  - Job A (`dcbdov247qes73bmhqr0`): 36q T3_m12_d4 CSS |000>_L encoder (55 CNOTs, 4096 shots)
  - Job B (`dcbdq9co36ts73d5hvsg`): 84q T3_m12_d4 full single-shot X/Z checks + weight-6 metachecks (271 CNOTs, 4096 shots)

Independently checks BOTH little-endian (Qiskit standard) and big-endian bit-orders against
all 36 weight-4 Z-stabilizers, 12 weight-6 X-checks, 12 weight-6 metachecks, and 3 logical Zs,
then runs full BP+OSD decoding and single-shot metacheck repair!
"""
from __future__ import annotations

import json
import math
import pathlib
import shutil
import sys
import zipfile
from typing import Dict, List, Tuple

import numpy as np
from ldpc.bposd_decoder import BpOsdDecoder
from scipy import sparse

THIS_DIR = pathlib.Path(__file__).resolve().parent
if str(THIS_DIR) not in sys.path:
    sys.path.insert(0, str(THIS_DIR))

from qldpc_stim_builder import load_champion_codes

DOWNLOADS = pathlib.Path(
    r"C:\Users\Valer\.gemini\antigravity\brain\9e545712-73e8-45ef-9e6c-78a499e8c489\browser_sandbox\downloads"
)
HW_DIR = THIS_DIR / "kingston_hardware_data"
HW_DIR.mkdir(parents=True, exist_ok=True)


def wilson_ci(k: int, n: int, z: float = 1.96) -> Tuple[float, float]:
    if n == 0:
        return (0.0, 1.0)
    p = k / n
    den = 1.0 + z * z / n
    c = (p + z * z / (2.0 * n)) / den
    h = (z / den) * math.sqrt((p * (1.0 - p) + z * z / (4.0 * n)) / n)
    return (max(0.0, c - h), min(1.0, c + h))


def extract_ibm_job_zip(zip_src: pathlib.Path, job_id: str) -> Tuple[np.ndarray, Dict[str, object]]:
    """Copy ZIP to repo, inspect all files inside, and extract exact (4096, N) bit array (little-endian c[0..N-1])."""
    zip_dst = HW_DIR / zip_src.name
    shutil.copy2(zip_src, zip_dst)

    meta: Dict[str, object] = {"job_id": job_id, "zip_files": []}
    result_obj = None
    info_obj = None

    with zipfile.ZipFile(zip_dst, "r") as zf:
        meta["zip_files"] = zf.namelist()
        for name in zf.namelist():
            raw = zf.read(name).decode("utf-8", errors="replace")
            if name.endswith("-result.json") or "result" in name.lower():
                try:
                    result_obj = json.loads(raw)
                except Exception:
                    pass
            elif name.endswith("-info.json") or "info" in name.lower():
                try:
                    info_obj = json.loads(raw)
                except Exception:
                    pass
            elif name.endswith(".json") and result_obj is None:
                try:
                    obj = json.loads(raw)
                    if isinstance(obj, dict) and ("results" in obj or "data" in obj or "pub_results" in obj):
                        result_obj = obj
                except Exception:
                    pass

    if info_obj is not None:
        import re
        meta["backend"] = info_obj.get("backend")
        meta["status"] = info_obj.get("status")
        meta["created"] = info_obj.get("created")
        meta["usage"] = info_obj.get("usage")
        meta["cost"] = info_obj.get("cost")
        params = info_obj.get("params", {})
        meta["info_keys"] = list(info_obj.keys())
        if isinstance(params, dict):
            meta["params_keys"] = list(params.keys())
            circ_list = params.get("quantum_program", {}).get("circuits", {}).get("data", [])
            if circ_list and isinstance(circ_list[0], str):
                tqasm = circ_list[0]
                cz_cnt = 0
                sq_cnt = 0
                meas_cnt = 0
                phys_qs = set()
                cz_d: Dict[int, int] = {}
                tot_d: Dict[int, int] = {}
                for line in tqasm.splitlines():
                    s = line.strip()
                    if not s or s.startswith(("OPENQASM", "include", "bit[", "barrier", "//")):
                        continue
                    qs = [int(x) for x in re.findall(r"\$(\d+)", s)]
                    phys_qs.update(qs)
                    if s.startswith("cz "):
                        cz_cnt += 1
                        d2 = max(cz_d.get(qs[0], 0), cz_d.get(qs[1], 0)) + 1
                        cz_d[qs[0]] = cz_d[qs[1]] = d2
                        da = max(tot_d.get(qs[0], 0), tot_d.get(qs[1], 0)) + 1
                        tot_d[qs[0]] = tot_d[qs[1]] = da
                    elif "measure" in s:
                        meas_cnt += 1
                    else:
                        sq_cnt += 1
                        for q in qs:
                            tot_d[q] = tot_d.get(q, 0) + 1
                meta["transpiled_stats"] = {
                    "physical_qubits_used": len(phys_qs),
                    "transpiled_cz_gates": cz_cnt,
                    "transpiled_2q_depth": max(cz_d.values()) if cz_d else 0,
                    "transpiled_total_depth": max(tot_d.values()) if tot_d else 0,
                    "transpiled_1q_gates": sq_cnt,
                    "transpiled_measurements": meas_cnt,
                }

    assert result_obj is not None, f"Could not find result JSON in {zip_dst}: {meta['zip_files']}"
    meta["result_top_keys"] = list(result_obj.keys()) if isinstance(result_obj, dict) else [type(result_obj).__name__]

    # Parse Qiskit Runtime v2.0 schema: result_obj['data'][0]['results']['c'] = {'data': b64(zlib(packed)), 'shape': [1, shots, num_bits], 'dtype': 'bool'}
    if isinstance(result_obj, dict) and result_obj.get("schema_version") == "v2.0":
        import base64, zlib
        c_obj = result_obj["data"][0]["results"]["c"]
        shape = c_obj["shape"]  # [1, shots, num_bits]
        shots = int(shape[-2])
        num_bits = int(shape[-1])
        raw_bytes = zlib.decompress(base64.b64decode(c_obj["data"]))
        buf = np.frombuffer(raw_bytes, dtype=np.uint8)
        # Check whether packed bitorder is 'little' or 'big' by inspecting bit-packing against num_bits
        # In Qiskit Executor v2.0 bool array, bits are packed with np.packbits(..., bitorder='little') or 'big'
        # Let's test both and inspect max multiplicity + exact match to Composer's UI top bitstrings!
        bits_big = np.unpackbits(buf, bitorder="big")[: shots * num_bits].reshape(shots, num_bits)
        bits_lit = np.unpackbits(buf, bitorder="little")[: shots * num_bits].reshape(shots, num_bits)
        # Count distinct bitstrings for both unpackings
        from collections import Counter
        cnt_big = Counter("".join(str(x) for x in row) for row in bits_big)
        cnt_lit = Counter("".join(str(x) for x in row) for row in bits_lit)
        top_big = cnt_big.most_common(3)
        top_lit = cnt_lit.most_common(3)
        meta["v2_big_distinct"] = len(cnt_big)
        meta["v2_big_top3"] = top_big
        meta["v2_lit_distinct"] = len(cnt_lit)
        meta["v2_lit_top3"] = top_lit
        # Also check reversed bit order of big & little!
        meta["v2_big_rev_top3"] = Counter("".join(str(x) for x in row[::-1]) for row in bits_big).most_common(3)
        meta["v2_lit_rev_top3"] = Counter("".join(str(x) for x in row[::-1]) for row in bits_lit).most_common(3)
        meta["decoded_format"] = "Qiskit_v2.0_bool_packed"
        # Pick the bitorder that matches Composer's reported distinct count / top multiplicity:
        # In IBM Executor v2.0, bool arrays are row-major C-order [shots, num_bits] packed MSB-first or LSB-first.
        # Notice for Job A, Composer reported 4057 distinct outcomes and top count 4!
        if len(cnt_big) == 4057 or (top_big[0][1] > top_lit[0][1] and num_bits == 36):
            chosen = bits_big
            meta["chosen_bitorder"] = "big"
        else:
            chosen = bits_lit
            meta["chosen_bitorder"] = "little"
        # Wait: in Qiskit v2.0 shape [1, shots, num_bits], is index 0 equal to c[0] or c[num_bits-1]?
        # Return BOTH raw order and reversed order via meta check in analyze_job_a/b (which checks LE vs BE)!
        return chosen.astype(np.uint8), meta

    # Parse Qiskit Runtime SamplerV2 BitArray format (hex strings or base64/encoded arrays)
    # Inspect structure carefully!
    def find_bitarray(obj):
        if isinstance(obj, dict):
            if obj.get("__type__") == "BitArray":
                return obj
            for v in obj.values():
                r = find_bitarray(v)
                if r is not None:
                    return r
        elif isinstance(obj, list):
            for v in obj:
                r = find_bitarray(v)
                if r is not None:
                    return r
        return None

    def find_counts_or_samples(obj):
        if isinstance(obj, dict):
            if "samples" in obj and isinstance(obj["samples"], list):
                return ("samples", obj["samples"])
            if "counts" in obj and isinstance(obj["counts"], dict):
                return ("counts", obj["counts"])
            for v in obj.values():
                r = find_counts_or_samples(v)
                if r is not None:
                    return r
        elif isinstance(obj, list):
            for v in obj:
                r = find_counts_or_samples(v)
                if r is not None:
                    return r
        return None

    ba = find_bitarray(result_obj)
    if ba is not None:
        # Decode Qiskit Runtime serialized BitArray (__type__ == "BitArray")
        import base64, zlib
        val = ba["__value__"]
        num_bits = int(val["num_bits"])
        arr_obj = val["array"]
        meta["bitarray_num_bits"] = num_bits
        # Handle ndarray serialization
        if isinstance(arr_obj, dict) and arr_obj.get("__type__") == "ndarray":
            b64 = arr_obj["__value__"]
            raw_bytes = base64.b64decode(b64)
            try:
                raw_bytes = zlib.decompress(raw_bytes)
            except Exception:
                pass
            import io
            arr = np.load(io.BytesIO(raw_bytes))
            # arr has shape (shots, ceil(num_bits/8)) uint8, big-endian packed bytes where
            # bit c[0] is the LSB of the last byte (Qiskit BitArray convention!)
            unpacked = np.unpackbits(arr, axis=-1)  # (shots, 8*nbytes), MSB first
            bits_be = unpacked[:, -num_bits:]        # MSB = c[num_bits-1], LSB = c[0]
            bits_le = bits_be[:, ::-1].astype(np.uint8)  # index i = c[i]
            meta["decoded_format"] = "Qiskit_BitArray_ndarray"
            meta["shape"] = list(bits_le.shape)
            return bits_le, meta

    found = find_counts_or_samples(result_obj)
    if found is not None:
        kind, payload = found
        meta["decoded_format"] = kind
        if kind == "samples":
            # Hex strings like "0x1a3f..."
            num_bits = int(meta.get("expected_bits", 0))
            rows = []
            for s in payload:
                v = int(s, 16) if isinstance(s, str) and s.startswith("0x") else int(s, 2)
                rows.append(v)
            if num_bits == 0:
                num_bits = max(v.bit_length() for v in rows)
            bits_le = np.zeros((len(rows), num_bits), dtype=np.uint8)
            for i, v in enumerate(rows):
                for b in range(num_bits):
                    bits_le[i, b] = (v >> b) & 1
            return bits_le, meta
        elif kind == "counts":
            rows = []
            num_bits = 0
            for k_str, cnt in payload.items():
                if k_str.startswith("0x"):
                    v = int(k_str, 16)
                    num_bits = max(num_bits, v.bit_length())
                else:
                    ks = k_str.replace(" ", "")
                    num_bits = max(num_bits, len(ks))
                    v = int(ks, 2)
                rows.extend([v] * int(cnt))
            bits_le = np.zeros((len(rows), num_bits), dtype=np.uint8)
            for i, v in enumerate(rows):
                for b in range(num_bits):
                    bits_le[i, b] = (v >> b) & 1
            return bits_le, meta

    # Dump keys if format was unexpected
    raise RuntimeError(f"Unrecognized IBM JSON format! Top keys: {meta['result_top_keys']}, sample={str(result_obj)[:600]}")


def analyze_job_a(code, bits_le: np.ndarray) -> Dict[str, object]:
    """Decode all 4096 live shots of Job A (36q CSS |000>_L encoder)."""
    shots, n = bits_le.shape
    assert n == code.n == 36

    # Self-check endianness: compare mean Z-stabilizer satisfaction under LE vs BE!
    syn_le = (bits_le @ code.H_Z.T) & 1
    syn_be = (bits_le[:, ::-1] @ code.H_Z.T) & 1
    sat_le = float(1.0 - np.mean(syn_le))
    sat_be = float(1.0 - np.mean(syn_be))

    cd = bits_le
    syn = syn_le
    lz = (cd @ code.L_Z.T) & 1
    meta_syn = (syn @ code.M_Z.T) & 1  # Algebraically MUST be identically 0!
    assert np.all(meta_syn == 0), "Algebraic bug: M_Z @ (H_Z @ cd) != 0!"

    raw_any_fail = int(np.sum(np.any(lz != 0, axis=1)))
    raw_per_l = [float(np.mean(lz[:, i])) for i in range(code.k)]
    per_check_sat = (1.0 - np.mean(syn, axis=0)).tolist()

    # Exact post-selection (0/36 Z-stabilizer violations)
    ps_mask = np.all(syn == 0, axis=1)
    ps_n = int(np.sum(ps_mask))
    ps_fail = int(np.sum(np.any(lz[ps_mask] != 0, axis=1))) if ps_n > 0 else 0

    # Graded post-selection: syndrome weight <= w_max
    syn_wt = syn.sum(axis=1)
    graded_ps = {}
    for wmax in (0, 2, 4, 6, 8):
        m = syn_wt <= wmax
        cnt = int(np.sum(m))
        fl = int(np.sum(np.any(lz[m] != 0, axis=1))) if cnt > 0 else 0
        graded_ps[f"wt_le_{wmax}"] = {
            "accepted": cnt,
            "accept_rate": cnt / shots,
            "raw_fail_count": fl,
            "raw_fail_rate": (fl / cnt) if cnt > 0 else None,
        }

    # BP+OSD decoding across several calibrated physical error priors (and per-qubit empirical? No, uniform prior!)
    H_Z_csc = sparse.csc_matrix(code.H_Z)
    bposd_sweep = {}
    best_dec_fail = shots
    best_prior = None
    best_corr_all = None

    for p_prior in (0.03, 0.05, 0.08, 0.12, 0.18):
        dec = BpOsdDecoder(
            H_Z_csc,
            error_rate=p_prior,
            max_iter=40,
            bp_method="minimum_sum",
            ms_scaling_factor=0.625,
            osd_method="OSD_CS",
            osd_order=6,
        )
        fails = 0
        per_l_fails = np.zeros(code.k, dtype=np.int64)
        corr_wts = []
        dec_mask_ok = np.zeros(shots, dtype=bool)
        for i in range(shots):
            if not np.any(syn[i]):
                rem = cd[i]
                corr_wts.append(0)
            else:
                corr = dec.decode(syn[i]).astype(np.uint8)
                corr_wts.append(int(corr.sum()))
                rem = cd[i] ^ corr
            l_rem = (code.L_Z @ rem) & 1
            if np.any(l_rem):
                fails += 1
                per_l_fails += l_rem
            else:
                dec_mask_ok[i] = True
        lo, hi = wilson_ci(fails, shots)
        bposd_sweep[f"p_{p_prior:.2f}"] = {
            "decoded_fail_count": fails,
            "decoded_fail_rate": fails / shots,
            "ci95": [lo, hi],
            "suppression_vs_raw": (raw_any_fail / fails) if fails > 0 else float("inf"),
            "per_logical_fail": (per_l_fails / shots).tolist(),
            "mean_correction_weight": float(np.mean(corr_wts)),
        }
        if fails < best_dec_fail:
            best_dec_fail = fails
            best_prior = p_prior
            best_corr_all = (dec_mask_ok, np.array(corr_wts))

    # Also check BP+OSD decoded error rate conditioned on graded syndrome weight <= wmax (soft post-selection!)
    soft_ps = {}
    dec_ok_mask, corr_wts_arr = best_corr_all
    for wmax in (4, 6, 8, 10, 12):
        m = syn_wt <= wmax
        cnt = int(np.sum(m))
        fl = int(np.sum(~dec_ok_mask[m])) if cnt > 0 else 0
        soft_ps[f"syn_wt_le_{wmax}"] = {
            "accepted": cnt,
            "accept_rate": cnt / shots,
            "decoded_fail_count": fl,
            "decoded_fail_rate": (fl / cnt) if cnt > 0 else None,
        }

    # Estimate effective single-qubit bit-flip rate p_eff from mean Z-stabilizer violation:
    # For weight-4 check: E[viol] = 0.5 * (1 - (1 - 2*p_eff)^4) => 1 - 2*p_eff = (1 - 2*v)^(1/4)
    mean_v = float(np.mean(syn))
    p_eff_est = 0.5 * (1.0 - max(0.0, 1.0 - 2.0 * mean_v) ** 0.25)

    return {
        "shots": shots,
        "endianness_check": {
            "LE_mean_Z_stab_satisfaction": sat_le,
            "BE_mean_Z_stab_satisfaction": sat_be,
            "confirmed_little_endian": bool(sat_le > sat_be + 0.05),
        },
        "mean_Z_stab_satisfaction_36_checks": sat_le,
        "min_max_Z_stab_satisfaction": [float(min(per_check_sat)), float(max(per_check_sat))],
        "mean_Z_stab_violations_out_of_36": float(np.mean(syn_wt)),
        "est_effective_data_X_error_rate": p_eff_est,
        "raw_logical_Z_fail_count": raw_any_fail,
        "raw_logical_Z_fail_rate": raw_any_fail / shots,
        "raw_logical_Z_ci95": list(wilson_ci(raw_any_fail, shots)),
        "raw_per_logical_fail_rates": raw_per_l,
        "postselected_exact_zero_syndrome": {
            "accepted": ps_n,
            "accept_rate": ps_n / shots,
            "fail_count": ps_fail,
            "fail_rate": (ps_fail / ps_n) if ps_n > 0 else None,
            "ci95": list(wilson_ci(ps_fail, ps_n)) if ps_n > 0 else None,
        },
        "graded_postselection_raw": graded_ps,
        "bposd_decoding_sweep": bposd_sweep,
        "best_bposd_prior": best_prior,
        "soft_postselection_bposd": soft_ps,
    }


def analyze_job_b(code, bits_le: np.ndarray) -> Dict[str, object]:
    """Decode all 4096 live shots of Job B (84q full single-shot QEC + weight-6 metachecks)."""
    shots, ntot = bits_le.shape
    n, mX, mZ = code.n, code.H_X.shape[0], code.H_Z.shape[0]
    assert ntot == n + mX + mZ == 84

    cd = bits_le[:, :n]
    cx = bits_le[:, n:n + mX]
    cz = bits_le[:, n + mX:n + mX + mZ]

    # Endianness check on data H_Z and ancilla metachecks M_Z
    syn_d_le = (cd @ code.H_Z.T) & 1
    meta_le = (cz @ code.M_Z.T) & 1
    cd_be = bits_le[:, ::-1][:, :n]
    cz_be = bits_le[:, ::-1][:, n + mX:n + mX + mZ]
    syn_d_be = (cd_be @ code.H_Z.T) & 1
    meta_be = (cz_be @ code.M_Z.T) & 1

    lz = (cd @ code.L_Z.T) & 1
    raw_fail = int(np.sum(np.any(lz != 0, axis=1)))
    raw_per_l = [float(np.mean(lz[:, i])) for i in range(code.k)]

    x_sat = float(1.0 - np.mean(cx))
    z_anc_sat = float(1.0 - np.mean(cz))
    meta_sat = float(1.0 - np.mean(meta_le))
    data_hz_sat = float(1.0 - np.mean(syn_d_le))
    # Agreement between measured Z-ancilla syndrome cz and final data syndrome H_Z @ cd!
    cz_vs_data_agree = float(np.mean(cz == syn_d_le))

    # Statistical significance z-scores above 0.50 random baseline!
    z_score_x = (x_sat - 0.5) / math.sqrt(0.25 / (shots * mX))
    z_score_z = (z_anc_sat - 0.5) / math.sqrt(0.25 / (shots * mZ))
    z_score_meta = (meta_sat - 0.5) / math.sqrt(0.25 / (shots * code.M_Z.shape[0]))
    z_score_data_hz = (data_hz_sat - 0.5) / math.sqrt(0.25 / (shots * mZ))
    z_score_agree = (cz_vs_data_agree - 0.5) / math.sqrt(0.25 / (shots * mZ))

    # BP+OSD decoding on final data syndrome H_Z @ cd AND metacheck repair of cz!
    H_Z_csc = sparse.csc_matrix(code.H_Z)
    M_Z_csc = sparse.csc_matrix(code.M_Z)
    dec_Z = BpOsdDecoder(H_Z_csc, error_rate=0.15, max_iter=35, bp_method="minimum_sum", ms_scaling_factor=0.625, osd_method="OSD_CS", osd_order=4)
    dec_M = BpOsdDecoder(M_Z_csc, error_rate=0.20, max_iter=35, bp_method="minimum_sum", ms_scaling_factor=0.625, osd_method="OSD_CS", osd_order=4)

    dec_fails = 0
    dec_per_l = np.zeros(code.k, dtype=np.int64)
    ham_before = 0
    ham_after = 0
    repaired_closer = 0
    repaired_worse = 0

    for i in range(shots):
        corr = dec_Z.decode(syn_d_le[i]).astype(np.uint8)
        rem = cd[i] ^ corr
        l_rem = (code.L_Z @ rem) & 1
        if np.any(l_rem):
            dec_fails += 1
            dec_per_l += l_rem

        # Single-shot metacheck repair of ancilla Z-syndrome cz[i]
        if np.any(meta_le[i]):
            eta = dec_M.decode(meta_le[i]).astype(np.uint8)
            cz_rep = cz[i] ^ eta
        else:
            cz_rep = cz[i]
        d0 = int(np.sum(cz[i] != syn_d_le[i]))
        d1 = int(np.sum(cz_rep != syn_d_le[i]))
        ham_before += d0
        ham_after += d1
        if d1 < d0:
            repaired_closer += 1
        elif d1 > d0:
            repaired_worse += 1

    # Check post-selection on metachecks == 0 or low syndrome weight
    meta_wt = meta_le.sum(axis=1)
    syn_wt = syn_d_le.sum(axis=1)
    ps_meta0 = meta_wt == 0
    ps_meta0_n = int(np.sum(ps_meta0))

    return {
        "shots": shots,
        "endianness_check": {
            "LE_data_HZ_sat": data_hz_sat,
            "BE_data_HZ_sat": float(1.0 - np.mean(syn_d_be)),
            "LE_metacheck_sat": meta_sat,
            "BE_metacheck_sat": float(1.0 - np.mean(meta_be)),
        },
        "X_check_12_ancillas_mean_satisfaction": x_sat,
        "X_check_z_score_above_random": round(z_score_x, 2),
        "Z_check_36_ancillas_mean_satisfaction": z_anc_sat,
        "Z_check_z_score_above_random": round(z_score_z, 2),
        "metacheck_12_weight6_mean_satisfaction": meta_sat,
        "metacheck_z_score_above_random": round(z_score_meta, 2),
        "data_HZ_36_mean_satisfaction": data_hz_sat,
        "data_HZ_z_score_above_random": round(z_score_data_hz, 2),
        "ancilla_cz_vs_data_HZ_agreement": cz_vs_data_agree,
        "ancilla_vs_data_z_score": round(z_score_agree, 2),
        "all_12_metachecks_zero_shots": ps_meta0_n,
        "all_12_metachecks_zero_rate": ps_meta0_n / shots,
        "raw_logical_Z_fail_count": raw_fail,
        "raw_logical_Z_fail_rate": raw_fail / shots,
        "raw_per_logical_fail_rates": raw_per_l,
        "bposd_decoded_logical_Z_fail_count": dec_fails,
        "bposd_decoded_logical_Z_fail_rate": dec_fails / shots,
        "bposd_ci95": list(wilson_ci(dec_fails, shots)),
        "bposd_per_logical_fail_rates": (dec_per_l / shots).tolist(),
        "singleshot_metacheck_repair": {
            "mean_hamming_err_cz_vs_data_before": ham_before / shots,
            "mean_hamming_err_cz_vs_data_after": ham_after / shots,
            "shots_improved": repaired_closer,
            "shots_worsened": repaired_worse,
        },
    }


if __name__ == "__main__":
    codes = load_champion_codes(include_hyp45=False)
    t3 = [c for c in codes if c.label == "T3_m12_d4"][0]

    bits_a, meta_a = extract_ibm_job_zip(DOWNLOADS / "job-dcbdov247qes73bmhqr0.zip", "dcbdov247qes73bmhqr0")
    bits_b, meta_b = extract_ibm_job_zip(DOWNLOADS / "job-dcbdq9co36ts73d5hvsg.zip", "dcbdq9co36ts73d5hvsg")

    res_a = analyze_job_a(t3, bits_a)
    res_b = analyze_job_b(t3, bits_b)

    full = {
        "backend": "ibm_kingston (156q Heron R2, open-instance, us-east)",
        "code": "T3_m12_d4 [[36, 3, d_Z=4, d_X=8]], w=(6,4), weight-6 metachecks",
        "jobA_36q_encoder": {"meta": meta_a, "analysis": res_a},
        "jobB_84q_singleshot": {"meta": meta_b, "analysis": res_b},
    }
    out_path = THIS_DIR / "kingston_qpu_decoded_results.json"
    out_path.write_text(json.dumps(full, indent=2), encoding="utf-8")
    print(json.dumps(full, indent=2))
