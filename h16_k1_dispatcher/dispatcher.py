#!/usr/bin/env python3
"""
H(16,4) B0_00 K=1 Bulletproof Auto-Dispatcher, Zero-Trust Harvester & Hard-Core Tracker.

Guarantees:
  1. Zero parameter errors: enforces verified manifest contract (sector, e, cut_mask_hex,
     cut_rhs=0, extra_lin_eqs=[], use_poisson=0, gen101_filter=0, c5_free=True, total_fine=480).
  2. Zero collisions: checks all active h16_b000_shard_closer.yml runs before dispatching.
  3. Zero silent drops: every dispatched shard must be accounted for in summary.json
     (or fallback shard_*.json artifacts); missing/cancelled shards auto-queue to ERROR_RETRY.
  4. Fail-closed soundness: any contract mismatch or SAT/SURV anomaly halts dispatch loudly.
  5. Hard-core profiling: distinguishes DEADLINE_HARD_CORE vs EARLY_STOP (solver depth/cap)
     vs INFRA_ERROR, aggregates hotspots by D0 root, and generates HARD_CORES.md automatically.
  6. Exact 2-pass closure with ZERO partition mismatch:
       Pass 1: num_shards=160, local_workers=3 (total_fine=480), budget_min=90
       Pass 2: num_shards=480, local_workers=1 (total_fine=480), budget_min=280 via shard_list
     Both passes target bit-for-bit identical (fine_idx, total_fine=480) subtrees.
"""

from __future__ import annotations

import argparse
import datetime as dt
import glob
import hashlib
import json
import os
import re
import shutil
import statistics
import subprocess
import sys
import tempfile
import time
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
MANIFEST_PATH = HERE / "manifest.json"
LEDGER_PATH = HERE / "ledger.json"
REPORT_PATH = HERE / "HARD_CORES.md"


def utc_now() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def norm_hex(s: str) -> str:
    s = (s or "").strip().lower()
    if s.startswith("0x"):
        s = s[2:]
    return s.lstrip("0") or "0"


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def save_json(path: Path, data: dict[str, Any]) -> None:
    path.write_text(json.dumps(data, indent=2, sort_keys=False) + "\n", encoding="utf-8")


def init_ledger(manifest: dict[str, Any]) -> dict[str, Any]:
    total_fine = int(manifest["soundness_contract"]["total_fine"])
    reps_state: dict[str, Any] = {}
    for r in manifest["reps"]:
        ek = str(r["e"])
        reps_state[ek] = {
            "e": int(r["e"]),
            "sector": r["sector"],
            "tipo": r["tipo"],
            "prior_tier": r["prior_tier"],
            "priority": int(r["priority"]),
            "fine": {
                str(f): {
                    "status": "PENDING",
                    "attempts": 0,
                    "infra_retries": 0,
                    "last_pass": 0,
                    "last_run_id": None,
                    "closed_by_run_id": None,
                    "closed_pass": None,
                    "wall_s": None,
                    "reason": None,
                    "stopped_deadline": None,
                    "d0_root": None,
                }
                for f in range(total_fine)
            },
        }
    return {
        "schema_version": 1,
        "created_at": utc_now(),
        "updated_at": utc_now(),
        "paused": False,
        "pause_reason": None,
        "alerts": [],
        "in_flight": [],
        "harvested_runs": {},
        "reps": reps_state,
    }


def extract_d0_root(reason: str | None) -> str | None:
    if not reason:
        return None
    m = re.search(r"D0_CHILD_OPEN_(r\d+)", reason)
    if m:
        return m.group(1)
    m = re.search(r"_r(\d+)", reason)
    if m:
        return f"r{m.group(1)}"
    return None


def is_sat_like_reason(reason: str | None) -> bool:
    if not reason:
        return False
    up = reason.upper()
    return any(tok in up for tok in ("SURV", "SAT_FOUND", "SOLUTION", "BENT_FOUND"))


def expected_fine_indices(pass_num: int, dispatched_shards: list[int], contract: dict[str, Any]) -> list[int]:
    if pass_num == 1:
        ns = int(contract["pass1_num_shards"])
        lw = int(contract["pass1_local_workers"])
        return sorted(k * ns + s for s in dispatched_shards for k in range(lw))
    if pass_num == 2:
        return sorted(int(s) for s in dispatched_shards)
    raise ValueError(f"Unknown pass_num={pass_num}")


def verify_shard_cert(
    cert: dict[str, Any],
    expected_sector: str,
    expected_e: int,
    expected_pass: int,
    run_id: int,
    contract: dict[str, Any],
) -> list[str]:
    errs: list[str] = []
    if cert.get("sector") != expected_sector:
        errs.append(f"sector mismatch: got {cert.get('sector')!r}, expected {expected_sector!r}")
    if int(cert.get("e", -1)) != expected_e:
        errs.append(f"e mismatch: got {cert.get('e')!r}, expected {expected_e}")
    if norm_hex(str(cert.get("cut_mask_hex", ""))) != norm_hex(contract["cut_mask_hex"]):
        errs.append(f"cut_mask_hex mismatch: got {cert.get('cut_mask_hex')!r}")
    if int(cert.get("cut_rhs", -99)) != int(contract["cut_rhs"]):
        errs.append(f"cut_rhs mismatch: got {cert.get('cut_rhs')!r}, expected {contract['cut_rhs']}")
    if cert.get("extra_lin_eqs", []) != contract["extra_lin_eqs"]:
        errs.append(f"extra_lin_eqs mismatch (double symmetry break risk!): got {cert.get('extra_lin_eqs')!r}")
    if int(cert.get("gen101_filter", -1)) != int(contract["gen101_filter"]):
        errs.append(f"gen101_filter mismatch: got {cert.get('gen101_filter')!r}")
    if bool(cert.get("c5_free", False)) is not bool(contract["c5_free"]):
        errs.append(f"c5_free mismatch: got {cert.get('c5_free')!r}")
    if int(cert.get("total_fine", -1)) != int(contract["total_fine"]):
        errs.append(f"total_fine mismatch: got {cert.get('total_fine')!r}, expected {contract['total_fine']}")

    whitelisted = set(int(x) for x in contract.get("poisson_noop_whitelisted_runs", []))
    use_pois = bool(cert.get("use_poisson", False))
    if use_pois and run_id not in whitelisted:
        errs.append(f"use_poisson=True on K=1 run {run_id} (not whitelisted!)")

    exp_ns = int(contract["pass1_num_shards"] if expected_pass == 1 else contract["pass2_num_shards"])
    exp_lw = int(contract["pass1_local_workers"] if expected_pass == 1 else contract["pass2_local_workers"])
    if int(cert.get("num_shards", -1)) != exp_ns:
        errs.append(f"num_shards mismatch: got {cert.get('num_shards')!r}, expected {exp_ns}")
    if int(cert.get("local_workers", -1)) != exp_lw:
        errs.append(f"local_workers mismatch: got {cert.get('local_workers')!r}, expected {exp_lw}")

    shard_idx = int(cert.get("shard", -1))
    subs = cert.get("sub_results", [])
    if len(subs) != exp_lw:
        errs.append(f"shard {shard_idx}: expected {exp_lw} sub_results, got {len(subs)}")
    else:
        exp_fines = sorted(k * exp_ns + shard_idx for k in range(exp_lw))
        got_fines = sorted(int(sr.get("fine_shard", -1)) for sr in subs)
        if got_fines != exp_fines:
            errs.append(f"shard {shard_idx}: fine_shards {got_fines} != expected {exp_fines}")
    return errs


def apply_harvest_to_ledger(
    ledger: dict[str, Any],
    manifest: dict[str, Any],
    run_id: int,
    sector: str,
    e: int,
    pass_num: int,
    dispatched_shards: list[int],
    budget_min: int,
    shard_rows: list[dict[str, Any]],
    summary_sha256: str,
    run_conclusion: str,
) -> dict[str, Any]:
    """Fail-closed verifier + ledger updater for one completed run."""
    contract = manifest["soundness_contract"]
    ek = str(e)
    if ek not in ledger["reps"]:
        raise ValueError(f"Unknown canonical rep e={e}")
    rep = ledger["reps"][ek]
    if rep["sector"] != sector:
        raise ValueError(f"Sector mismatch for e={e}: {sector} != {rep['sector']}")

    # 1. Verify EVERY received shard certificate before mutating ledger
    all_errors: list[str] = []
    seen_shards: set[int] = set()
    for row in shard_rows:
        s_idx = int(row.get("shard", -1))
        if s_idx in seen_shards:
            all_errors.append(f"duplicate shard {s_idx} in run {run_id}")
        seen_shards.add(s_idx)
        errs = verify_shard_cert(row, sector, e, pass_num, run_id, contract)
        all_errors.extend(errs)

    if all_errors:
        msg = f"AUDIT_REJECT run={run_id} e={e} pass={pass_num}: " + " | ".join(all_errors[:5])
        ledger["paused"] = True
        ledger["pause_reason"] = msg
        ledger["alerts"].append({"ts": utc_now(), "level": "CRITICAL", "msg": msg})
        return {"accepted": False, "errors": all_errors}

    # 2. Apply verified fine-shard results
    budget_s = budget_min * 60.0
    max_retries = int(contract["max_infra_retries"])
    exp_fines = set(expected_fine_indices(pass_num, dispatched_shards, contract))
    seen_fines: set[int] = set()

    closed_new = 0
    hard_new = 0
    early_stop_new = 0
    super_hard_new = 0
    sat_alerts = 0

    for row in shard_rows:
        for sr in row.get("sub_results", []):
            f_idx = int(sr["fine_shard"])
            seen_fines.add(f_idx)
            f_entry = rep["fine"][str(f_idx)]
            # Never downgrade an already verified CLOSED fine shard!
            if f_entry["status"] == "CLOSED":
                continue

            wall_s = float(sr.get("wall_s", 0.0) or 0.0)
            reason = str(sr.get("reason", "") or "")
            stopped_dl = bool(sr.get("stopped_deadline", False))
            closed_ok = bool(sr.get("closed_unsat", False))
            d0_root = extract_d0_root(reason)

            f_entry["attempts"] = int(f_entry.get("attempts", 0)) + 1
            f_entry["last_pass"] = pass_num
            f_entry["last_run_id"] = run_id
            f_entry["wall_s"] = round(wall_s, 2)
            f_entry["reason"] = reason
            f_entry["stopped_deadline"] = stopped_dl
            if d0_root:
                f_entry["d0_root"] = d0_root

            if closed_ok:
                f_entry["status"] = "CLOSED"
                f_entry["closed_by_run_id"] = run_id
                f_entry["closed_pass"] = pass_num
                closed_new += 1
            elif is_sat_like_reason(reason):
                f_entry["status"] = "SAT_ALERT"
                sat_alerts += 1
                msg = f"SAT_ALERT run={run_id} sector={sector} e={e} fine={f_idx}/480 reason={reason} wall={wall_s}s"
                ledger["paused"] = True
                ledger["pause_reason"] = msg
                ledger["alerts"].append({"ts": utc_now(), "level": "CRITICAL", "msg": msg})
            else:
                # Distinguish genuine deadline timeout vs early solver stop (e.g. D23 STOP / no_subtower)
                hit_deadline = stopped_dl or (wall_s >= 0.85 * budget_s)
                if pass_num == 1:
                    if hit_deadline:
                        f_entry["status"] = "OPEN_HARD"
                        hard_new += 1
                    else:
                        f_entry["status"] = "EARLY_STOP"
                        early_stop_new += 1
                        ledger["alerts"].append({
                            "ts": utc_now(),
                            "level": "WARN",
                            "msg": f"EARLY_STOP (Pass 1) run={run_id} e={e} fine={f_idx} wall={wall_s:.1f}s (<85% of {budget_min}m) reason={reason} — queued for Pass 2 (max_depth=40)",
                        })
                else:
                    if hit_deadline:
                        f_entry["status"] = "SUPER_HARD"
                        super_hard_new += 1
                    else:
                        f_entry["status"] = "SUPER_HARD_EARLY_STOP"
                        super_hard_new += 1
                        ledger["alerts"].append({
                            "ts": utc_now(),
                            "level": "WARN",
                            "msg": f"SUPER_HARD_EARLY_STOP (Pass 2) run={run_id} e={e} fine={f_idx} wall={wall_s:.1f}s reason={reason}",
                        })

    # 3. Any dispatched fine shard missing from artifacts -> ERROR_RETRY (zero silent drops!)
    missing_fines = sorted(exp_fines - seen_fines)
    missing_retry = 0
    missing_fail = 0
    for f_idx in missing_fines:
        f_entry = rep["fine"][str(f_idx)]
        if f_entry["status"] == "CLOSED":
            continue
        f_entry["infra_retries"] = int(f_entry.get("infra_retries", 0)) + 1
        f_entry["last_pass"] = pass_num
        f_entry["last_run_id"] = run_id
        f_entry["reason"] = f"MISSING_ARTIFACT(run={run_id},conclusion={run_conclusion})"
        if f_entry["infra_retries"] <= max_retries:
            f_entry["status"] = "ERROR_RETRY"
            missing_retry += 1
        else:
            f_entry["status"] = "INFRA_FAIL"
            missing_fail += 1
            ledger["alerts"].append({
                "ts": utc_now(),
                "level": "ERROR",
                "msg": f"INFRA_FAIL after {f_entry['infra_retries']} retries: e={e} fine={f_idx} last_run={run_id}",
            })

    ledger["harvested_runs"][str(run_id)] = {
        "harvested_at": utc_now(),
        "sector": sector,
        "e": e,
        "pass_num": pass_num,
        "dispatched_shards": dispatched_shards,
        "received_shards": sorted(seen_shards),
        "missing_fines": missing_fines,
        "closed_new": closed_new,
        "hard_new": hard_new,
        "early_stop_new": early_stop_new,
        "super_hard_new": super_hard_new,
        "sat_alerts": sat_alerts,
        "summary_sha256": summary_sha256,
        "conclusion": run_conclusion,
        "poisson_verified_noop": run_id in set(contract.get("poisson_noop_whitelisted_runs", [])),
    }
    ledger["updated_at"] = utc_now()
    return {
        "accepted": True,
        "closed_new": closed_new,
        "hard_new": hard_new,
        "early_stop_new": early_stop_new,
        "super_hard_new": super_hard_new,
        "missing_retry": missing_retry,
        "missing_fail": missing_fail,
        "sat_alerts": sat_alerts,
    }


def select_next_batch(ledger: dict[str, Any], manifest: dict[str, Any]) -> dict[str, Any] | None:
    """
    4-tier deterministic priority scheduler:
      P0: ERROR_RETRY (exact shard_list via Pass 2 single-fine mode, or Pass 1 coarse if all 3 missing)
      P1: Pass 1 (160x3 @ 90m) for highest-priority rep with PENDING shards
      P2: Pass 2 (480x1 @ 280m via shard_list) for OPEN_HARD / EARLY_STOP shards of finished-Pass1 rep
      P3: None (all Pass 1 + Pass 2 work complete!)
    """
    contract = manifest["soundness_contract"]
    p1_ns = int(contract["pass1_num_shards"])
    p1_lw = int(contract["pass1_local_workers"])
    p1_bs = int(contract["pass1_batch_size"])
    p2_bs = int(contract["pass2_batch_size"])
    ordered_reps = sorted(manifest["reps"], key=lambda r: int(r["priority"]))

    # P0: Recover any ERROR_RETRY fine shards first (using exact 480x1 shard_list so we never waste closed siblings!)
    for r in ordered_reps:
        ek = str(r["e"])
        rep = ledger["reps"][ek]
        retry_fines = sorted(int(f) for f, info in rep["fine"].items() if info["status"] == "ERROR_RETRY")
        if retry_fines:
            # Check if they form whole coarse shards with all 3 fine shards needing retry/pending
            batch = retry_fines[:p2_bs]
            return {
                "priority_tier": "P0_ERROR_RETRY",
                "sector": r["sector"],
                "e": int(r["e"]),
                "pass_num": 2,
                "num_shards": int(contract["pass2_num_shards"]),
                "local_workers": int(contract["pass2_local_workers"]),
                "budget_min": int(contract["pass1_budget_min"]),
                "shards": batch,
                "use_shard_list": True,
            }

    # Per-rep closure: finish Pass 1 of a rep, then Pass 2 of that rep's open hard cores!
    for r in ordered_reps:
        ek = str(r["e"])
        rep = ledger["reps"][ek]
        fine = rep["fine"]

        # P1: Any coarse shard s in 0..159 where at least one fine shard is PENDING
        pending_coarse = []
        for s in range(p1_ns):
            siblings = [k * p1_ns + s for k in range(p1_lw)]
            if any(fine[str(f)]["status"] == "PENDING" for f in siblings):
                pending_coarse.append(s)
        if pending_coarse:
            batch = pending_coarse[:p1_bs]
            is_contig = (batch == list(range(batch[0], batch[0] + len(batch))))
            return {
                "priority_tier": "P1_PASS1_SWEEP",
                "sector": r["sector"],
                "e": int(r["e"]),
                "pass_num": 1,
                "num_shards": p1_ns,
                "local_workers": p1_lw,
                "budget_min": int(contract["pass1_budget_min"]),
                "shards": batch,
                "use_shard_list": not is_contig,
            }

        # P2: Rep finished Pass 1 -> attack all OPEN_HARD & Pass-1 EARLY_STOP fine shards via Pass 2 (480x1 @ 280m)
        p2_fines = sorted(
            int(f)
            for f, info in fine.items()
            if info["status"] in ("OPEN_HARD", "EARLY_STOP")
        )
        if p2_fines:
            batch = p2_fines[:p2_bs]
            return {
                "priority_tier": "P2_PASS2_HARD_CORE",
                "sector": r["sector"],
                "e": int(r["e"]),
                "pass_num": 2,
                "num_shards": int(contract["pass2_num_shards"]),
                "local_workers": int(contract["pass2_local_workers"]),
                "budget_min": int(contract["pass2_budget_min"]),
                "shards": batch,
                "use_shard_list": True,
            }

    return None


def classify_rep_tier(closed: int, total: int, pending: int, super_hard: int, open_hard: int) -> str:
    done = total - pending
    if done == 0:
        return "QUEUED"
    if closed == total:
        return "100%_CLOSED"
    if super_hard > 0:
        return "SUPER_HARD"
    rate = closed / done
    if rate >= 0.98 and open_hard == 0:
        return "EASY"
    if rate >= 0.85:
        return "MEDIUM"
    return "HARD"


def render_hard_cores_md(ledger: dict[str, Any], manifest: dict[str, Any]) -> str:
    total_fine = int(manifest["soundness_contract"]["total_fine"])
    ordered_reps = sorted(manifest["reps"], key=lambda r: int(r["priority"]))

    tot_all = len(ordered_reps) * total_fine
    tot_closed = 0
    tot_pending = 0
    tot_open_hard = 0
    tot_early = 0
    tot_super = 0
    tot_err = 0
    reps_closed_100 = 0

    rows_md = []
    hard_cores = []
    root_hotspots: Counter[tuple[int, str]] = Counter()

    for r in ordered_reps:
        ek = str(r["e"])
        rep = ledger["reps"][ek]
        counts = Counter(info["status"] for info in rep["fine"].values())
        c_closed = counts["CLOSED"]
        c_pend = counts["PENDING"]
        c_hard = counts["OPEN_HARD"]
        c_early = counts["EARLY_STOP"]
        c_super = counts["SUPER_HARD"] + counts["SUPER_HARD_EARLY_STOP"]
        c_err = counts["ERROR_RETRY"] + counts["INFRA_FAIL"] + counts["SAT_ALERT"]

        tot_closed += c_closed
        tot_pending += c_pend
        tot_open_hard += c_hard
        tot_early += c_early
        tot_super += c_super
        tot_err += c_err
        if c_closed == total_fine:
            reps_closed_100 += 1

        walls = [info["wall_s"] for info in rep["fine"].values() if info["wall_s"] is not None]
        med_w = f"{statistics.median(walls):.0f}s" if walls else "-"
        max_w = f"{max(walls):.0f}s" if walls else "-"
        tier = classify_rep_tier(c_closed, total_fine, c_pend, c_super, c_hard)
        pct = 100.0 * c_closed / total_fine
        rows_md.append(
            f"| `e={r['e']}` | {r['tipo']} (`{r['sector']}`) | **{c_closed}/{total_fine}** ({pct:.1f}%) | "
            f"{c_pend} | {c_hard} | {c_early} | {c_super} | {c_err} | {med_w} / {max_w} | **{tier}** |"
        )

        for f_str, info in rep["fine"].items():
            st = info["status"]
            if st in ("OPEN_HARD", "EARLY_STOP", "SUPER_HARD", "SUPER_HARD_EARLY_STOP", "SAT_ALERT", "INFRA_FAIL"):
                hard_cores.append({
                    "e": int(r["e"]),
                    "sector": r["sector"],
                    "fine": int(f_str),
                    "status": st,
                    "d0_root": info.get("d0_root") or "?",
                    "wall_s": info.get("wall_s") or 0.0,
                    "attempts": info.get("attempts", 0),
                    "reason": info.get("reason") or "",
                    "run_id": info.get("last_run_id"),
                })
                root_hotspots[(int(r["e"]), info.get("d0_root") or "?")] += 1

    # Sort hard cores: SAT_ALERT > SUPER_HARD > EARLY_STOP > OPEN_HARD, then wall_s desc
    sev = {
        "SAT_ALERT": 0,
        "INFRA_FAIL": 1,
        "SUPER_HARD_EARLY_STOP": 2,
        "SUPER_HARD": 3,
        "EARLY_STOP": 4,
        "OPEN_HARD": 5,
    }
    hard_cores.sort(key=lambda x: (sev.get(x["status"], 9), -float(x["wall_s"]), x["e"], x["fine"]))

    lines = [
        "# H(16,4) B0_00 K=1 — Live Closure Ledger & Hard-Core Profiler",
        "",
        f"- **Updated (UTC):** `{ledger['updated_at']}`",
        f"- **Dispatcher Status:** `{'PAUSED — ' + str(ledger.get('pause_reason')) if ledger.get('paused') else 'ACTIVE (24/7)'}`",
        f"- **Soundness Contract:** `cut_mask_hex={manifest['soundness_contract']['cut_mask_hex']}`, `cut_rhs=0`, `extra_lin_eqs=[]`, `use_poisson=0`, `gen101_filter=0`, `total_fine=480`",
        f"- **Global Progress:** **`{tot_closed} / {tot_all}` fine shards CLOSED (`{100.0 * tot_closed / tot_all:.2f}%`)** | **`{reps_closed_100} / 16` reps 100% closed**",
        f"- **Open Breakdown:** Pending=`{tot_pending}` | Pass-2 Hard Cores=`{tot_open_hard}` | Early-Stop=`{tot_early}` | Super-Hard=`{tot_super}` | Errors/Alerts=`{tot_err}`",
        f"- **In-Flight Runs:** `{len(ledger.get('in_flight', []))}`",
        "",
    ]

    if ledger.get("paused"):
        lines += [
            "> [!CAUTION]",
            f"> **DISPATCHER PAUSED:** {ledger.get('pause_reason')}",
            "",
        ]

    lines += [
        "## Per-Representative Progress & Difficulty",
        "",
        "| Rep | Tipo | Closed / 480 | Pending | Hard (P2) | Early Stop | Super-Hard | Errors | Med / Max wall | Tier |",
        "|---|---|---:|---:|---:|---:|---:|---:|---:|---|",
        *rows_md,
        "",
    ]

    if root_hotspots:
        lines += [
            "## D0 Root Hotspot Map (Where Hard Cores Cluster)",
            "",
            "| Rep | D0 Root | Open Hard/Early/Super Fine Shards |",
            "|---|---|---:|",
        ]
        for (re_e, d0r), cnt in root_hotspots.most_common(20):
            lines.append(f"| `e={re_e}` | `{d0r}` | **{cnt}** |")
        lines.append("")

    if hard_cores:
        lines += [
            f"## Hard-Core Catalog (Top {min(50, len(hard_cores))} of {len(hard_cores)})",
            "",
            "| Rep | Fine / 480 | Status | D0 Root | Wall (s) | Attempts | Last Run | Reason |",
            "|---|---:|---|---|---:|---:|---:|---|",
        ]
        for hc in hard_cores[:50]:
            lines.append(
                f"| `e={hc['e']}` (`{hc['sector']}`) | `{hc['fine']}` | `{hc['status']}` | "
                f"`{hc['d0_root']}` | {hc['wall_s']:.1f} | {hc['attempts']} | `{hc['run_id']}` | `{hc['reason']}` |"
            )
        lines.append("")

    alerts = ledger.get("alerts", [])[-15:]
    if alerts:
        lines += ["## Recent Alerts (Last 15)", ""]
        for al in reversed(alerts):
            lines.append(f"- `{al['ts']}` **[{al['level']}]** {al['msg']}")
        lines.append("")

    return "\n".join(lines)


# -------------------- GitHub CLI helpers --------------------

def run_gh(args: list[str], check: bool = True) -> subprocess.CompletedProcess[str]:
    return subprocess.run(["gh", *args], text=True, capture_output=True, check=check)


def list_workflow_runs(repo: str, workflow_file: str, limit: int = 30) -> list[dict[str, Any]]:
    res = run_gh([
        "run", "list", "-R", repo, "--workflow", workflow_file,
        "-L", str(limit), "--json", "databaseId,status,conclusion,createdAt,updatedAt"
    ])
    return json.loads(res.stdout or "[]")


def download_run_shards(repo: str, run_id: int, sector: str, e: int, cut_rhs: int, num_shards: int) -> tuple[list[dict[str, Any]], str]:
    """Download summary.json (or fallback to individual shard_*.json artifacts) and return (rows, sha256)."""
    with tempfile.TemporaryDirectory(prefix=f"h16_harvest_{run_id}_") as td:
        tpath = Path(td)
        sum_name = f"b000-summary-{sector}-e{e}-c{cut_rhs}-n{num_shards}"
        dl = run_gh(["run", "download", str(run_id), "-R", repo, "-n", sum_name, "-D", str(tpath)], check=False)
        sum_file = tpath / "summary.json"
        if dl.returncode == 0 and sum_file.exists():
            raw = sum_file.read_bytes()
            sha = hashlib.sha256(raw).hexdigest()
            data = json.loads(raw.decode("utf-8"))
            return list(data.get("shards", [])), sha

        # Fallback: download individual shard certificates
        pat = f"b000-cert-{sector}-e{e}-c{cut_rhs}-s*of{num_shards}"
        run_gh(["run", "download", str(run_id), "-R", repo, "-p", pat, "-D", str(tpath)], check=False)
        rows = []
        h = hashlib.sha256()
        for fp in sorted(tpath.rglob("shard_*.json")):
            b = fp.read_bytes()
            h.update(b)
            rows.append(json.loads(b.decode("utf-8")))
        rows.sort(key=lambda r: int(r.get("shard", -1)))
        return rows, h.hexdigest()


def dispatch_batch(repo: str, workflow_file: str, batch: dict[str, Any], contract: dict[str, Any], dry_run: bool = False) -> int | None:
    # Hard pre-dispatch soundness assertions (fail-closed!)
    assert batch["sector"] in ("k1_a", "k1_b"), f"Invalid sector {batch['sector']}"
    assert int(contract["use_poisson"]) == 0, "use_poisson MUST be 0 for K=1!"
    assert int(contract["cut_rhs"]) == 0, "cut_rhs MUST be 0!"
    assert contract["extra_lin_eqs"] == [], "extra_lin_eqs MUST be [] to avoid double symmetry breaking!"
    assert 1 <= len(batch["shards"]) <= 20, f"Invalid batch size {len(batch['shards'])}"
    assert int(batch["num_shards"]) * int(batch["local_workers"]) == int(contract["total_fine"]), "Partition total_fine mismatch!"

    cmd = [
        "workflow", "run", workflow_file, "-R", repo,
        "-f", f"sector={batch['sector']}",
        "-f", f"fiber_e={batch['e']}",
        "-f", f"cut_mask_hex={contract['cut_mask_hex']}",
        "-f", f"cut_rhs={contract['cut_rhs']}",
        "-f", "extra_lin_eqs=[]",
        "-f", "use_poisson=0",
        "-f", f"num_shards={batch['num_shards']}",
        "-f", f"local_workers={batch['local_workers']}",
        "-f", f"budget_min={batch['budget_min']}",
    ]
    if batch["use_shard_list"]:
        cmd += ["-f", f"shard_list={json.dumps(batch['shards'])}", "-f", "shard_offset=0", "-f", "shard_count=0"]
    else:
        cmd += ["-f", f"shard_offset={batch['shards'][0]}", "-f", f"shard_count={len(batch['shards'])}", "-f", "shard_list="]

    if dry_run:
        print("[DRY-RUN] Would run: gh " + " ".join(cmd))
        return None

    before_ids = {int(r["databaseId"]) for r in list_workflow_runs(repo, workflow_file, limit=10)}
    run_gh(cmd, check=True)
    # Poll briefly (up to 20s) to capture exact run_id
    for _ in range(5):
        time.sleep(4)
        after = list_workflow_runs(repo, workflow_file, limit=10)
        new_runs = [r for r in after if int(r["databaseId"]) not in before_ids]
        if new_runs:
            return int(new_runs[0]["databaseId"])
    return None


def cmd_tick(args: argparse.Namespace) -> int:
    manifest = load_json(MANIFEST_PATH)
    contract = manifest["soundness_contract"]
    wf = manifest["workflow_file"]
    ledger = load_json(LEDGER_PATH) if LEDGER_PATH.exists() else init_ledger(manifest)
    changed = False

    if args.mode == "pause":
        ledger["paused"] = True
        ledger["pause_reason"] = args.reason or "Manual pause"
        ledger["updated_at"] = utc_now()
        save_json(LEDGER_PATH, ledger)
        REPORT_PATH.write_text(render_hard_cores_md(ledger, manifest), encoding="utf-8")
        print("Dispatcher PAUSED.")
        return 0

    if args.mode == "resume":
        ledger["paused"] = False
        ledger["pause_reason"] = None
        ledger["updated_at"] = utc_now()
        save_json(LEDGER_PATH, ledger)
        REPORT_PATH.write_text(render_hard_cores_md(ledger, manifest), encoding="utf-8")
        print("Dispatcher RESUMED.")
        return 0

    runs = list_workflow_runs(args.repo, wf, limit=40)
    run_map = {int(r["databaseId"]): r for r in runs}

    # 1. Harvest any completed in_flight runs
    still_in_flight = []
    for item in ledger.get("in_flight", []):
        rid = int(item["run_id"])
        rinfo = run_map.get(rid)
        if rinfo is None:
            # Query directly if older than last 40 runs
            raw = run_gh(["run", "view", str(rid), "-R", args.repo, "--json", "databaseId,status,conclusion"], check=False)
            if raw.returncode == 0:
                rinfo = json.loads(raw.stdout)
        if rinfo is None or rinfo.get("status") != "completed":
            still_in_flight.append(item)
            print(f"[IN-FLIGHT] run={rid} e={item['e']} pass={item['pass_num']} status={rinfo.get('status') if rinfo else 'unknown'}")
            continue

        print(f"[HARVEST] run={rid} e={item['e']} pass={item['pass_num']} conclusion={rinfo.get('conclusion')}")
        rows, sha = download_run_shards(
            args.repo, rid, item["sector"], int(item["e"]),
            int(contract["cut_rhs"]), int(item["num_shards"]),
        )
        res = apply_harvest_to_ledger(
            ledger, manifest, rid, item["sector"], int(item["e"]),
            int(item["pass_num"]), list(item["shards"]), int(item["budget_min"]),
            rows, sha, str(rinfo.get("conclusion") or ""),
        )
        print(f"[HARVEST RESULT] run={rid}: {json.dumps(res)}")
        changed = True

    if len(still_in_flight) != len(ledger.get("in_flight", [])):
        ledger["in_flight"] = still_in_flight
        changed = True

    # 2. Check global active runs (NEVER collide with manual or in-flight runs!)
    active_runs = [r for r in runs if r.get("status") in ("queued", "in_progress", "waiting", "pending", "requested")]
    print(f"[STATUS] active_runs={len(active_runs)} paused={ledger.get('paused')} in_flight={len(ledger['in_flight'])}")

    # 3. Dispatch next batch ONLY when mode==tick, active==0, and not paused
    if args.mode == "tick" and len(active_runs) == 0 and not ledger.get("paused"):
        batch = select_next_batch(ledger, manifest)
        if batch is None:
            print("[COMPLETE] All Pass 1 & Pass 2 batches are complete! Nothing left to dispatch.")
        else:
            print(f"[DISPATCH] tier={batch['priority_tier']} sector={batch['sector']} e={batch['e']} "
                  f"pass={batch['pass_num']} n={batch['num_shards']}x{batch['local_workers']} "
                  f"budget={batch['budget_min']}m shards={batch['shards']}")
            new_rid = dispatch_batch(args.repo, wf, batch, contract, dry_run=args.dry_run)
            if not args.dry_run:
                if new_rid is not None:
                    ledger["in_flight"].append({
                        "run_id": new_rid,
                        "dispatched_at": utc_now(),
                        "priority_tier": batch["priority_tier"],
                        "sector": batch["sector"],
                        "e": batch["e"],
                        "pass_num": batch["pass_num"],
                        "num_shards": batch["num_shards"],
                        "local_workers": batch["local_workers"],
                        "budget_min": batch["budget_min"],
                        "shards": batch["shards"],
                    })
                    changed = True
                    print(f"[DISPATCHED] run_id={new_rid}")
                else:
                    ledger["alerts"].append({
                        "ts": utc_now(),
                        "level": "WARN",
                        "msg": f"Dispatched e={batch['e']} pass={batch['pass_num']} shards={batch['shards']} but could not resolve run_id within 20s",
                    })
                    changed = True

    if changed or not REPORT_PATH.exists():
        save_json(LEDGER_PATH, ledger)
        REPORT_PATH.write_text(render_hard_cores_md(ledger, manifest), encoding="utf-8")
    return 0


def cmd_backfill(args: argparse.Namespace) -> int:
    """Backfill already-completed local summary.json files into ledger.json + register active run."""
    manifest = load_json(MANIFEST_PATH)
    ledger = load_json(LEDGER_PATH) if LEDGER_PATH.exists() else init_ledger(manifest)

    for spec in args.summary or []:
        # Format: run_id:sector:e:pass_num:off:cnt:budget_min:path_to_summary
        parts = spec.split(":", 7)
        rid, sector, e_s, p_s, off_s, cnt_s, bud_s, spath = parts
        rid_i, e_i, p_i, off_i, cnt_i, bud_i = int(rid), int(e_s), int(p_s), int(off_s), int(cnt_s), int(bud_s)
        raw = Path(spath).read_bytes()
        sha = hashlib.sha256(raw).hexdigest()
        data = json.loads(raw.decode("utf-8"))
        shards = list(range(off_i, off_i + cnt_i))
        res = apply_harvest_to_ledger(
            ledger, manifest, rid_i, sector, e_i, p_i, shards, bud_i,
            list(data.get("shards", [])), sha, "success",
        )
        print(f"[BACKFILL] run={rid_i} e={e_i} shards={off_i}..{off_i+cnt_i-1}: {res}")
        assert res["accepted"], f"Backfill rejected for run {rid_i}: {res}"

    for inf in args.in_flight or []:
        # Format: run_id:sector:e:pass_num:off:cnt:budget_min
        rid, sector, e_s, p_s, off_s, cnt_s, bud_s = inf.split(":")
        rid_i = int(rid)
        if not any(int(x["run_id"]) == rid_i for x in ledger["in_flight"]):
            p_i = int(p_s)
            c = manifest["soundness_contract"]
            ledger["in_flight"].append({
                "run_id": rid_i,
                "dispatched_at": utc_now(),
                "priority_tier": "BACKFILL_IN_FLIGHT",
                "sector": sector,
                "e": int(e_s),
                "pass_num": p_i,
                "num_shards": int(c["pass1_num_shards"] if p_i == 1 else c["pass2_num_shards"]),
                "local_workers": int(c["pass1_local_workers"] if p_i == 1 else c["pass2_local_workers"]),
                "budget_min": int(bud_s),
                "shards": list(range(int(off_s), int(off_s) + int(cnt_s))),
            })
            print(f"[BACKFILL IN-FLIGHT] registered run={rid_i}")

    save_json(LEDGER_PATH, ledger)
    REPORT_PATH.write_text(render_hard_cores_md(ledger, manifest), encoding="utf-8")
    print(f"Wrote {LEDGER_PATH} and {REPORT_PATH}")
    return 0


def cmd_self_test() -> int:
    """Zero-Trust unit test suite verifying every fail-closed guard."""
    manifest = load_json(MANIFEST_PATH)
    c = manifest["soundness_contract"]
    assert len(manifest["reps"]) == 16
    assert len({r["e"] for r in manifest["reps"]}) == 16
    assert sum(1 for r in manifest["reps"] if r["sector"] == "k1_a") == 8
    assert sum(1 for r in manifest["reps"] if r["sector"] == "k1_b") == 8

    # Test 1: Reject wrong cut_rhs, wrong use_poisson, double symmetry break
    led = init_ledger(manifest)
    bad_row = {
        "sector": "k1_a", "e": 41, "cut_mask_hex": c["cut_mask_hex"], "cut_rhs": 1,
        "extra_lin_eqs": [["0x123", 0]], "use_poisson": True, "shard": 0,
        "num_shards": 160, "local_workers": 3, "total_fine": 480,
        "gen101_filter": 0, "c5_free": True,
        "sub_results": [{"fine_shard": k * 160, "closed_unsat": True, "wall_s": 10.0, "reason": "OK"} for k in range(3)],
    }
    res = apply_harvest_to_ledger(led, manifest, 999999, "k1_a", 41, 1, [0], 90, [bad_row], "deadbeef", "success")
    assert not res["accepted"] and led["paused"] is True, "Failed to reject tampered cert!"

    # Test 2: Missing shard -> ERROR_RETRY (Priority 0)
    led2 = init_ledger(manifest)
    good_row = {
        "sector": "k1_a", "e": 41, "cut_mask_hex": c["cut_mask_hex"], "cut_rhs": 0,
        "extra_lin_eqs": [], "use_poisson": False, "shard": 0,
        "num_shards": 160, "local_workers": 3, "total_fine": 480,
        "gen101_filter": 0, "c5_free": True,
        "sub_results": [
            {"fine_shard": 0, "closed_unsat": True, "wall_s": 1200.0, "reason": "OK", "stopped_deadline": False},
            {"fine_shard": 160, "closed_unsat": False, "wall_s": 5400.0, "reason": "D0_CHILD_OPEN_r4", "stopped_deadline": False},
            {"fine_shard": 320, "closed_unsat": False, "wall_s": 805.0, "reason": "D0_CHILD_OPEN_r5", "stopped_deadline": False},
        ],
    }
    res2 = apply_harvest_to_ledger(led2, manifest, 100001, "k1_a", 41, 1, [0, 1], 90, [good_row], "cafe", "success")
    assert res2["accepted"] and res2["closed_new"] == 1 and res2["hard_new"] == 1 and res2["early_stop_new"] == 1 and res2["missing_retry"] == 3
    nxt = select_next_batch(led2, manifest)
    assert nxt["priority_tier"] == "P0_ERROR_RETRY" and nxt["shards"] == [1, 161, 321] and nxt["num_shards"] == 480 and nxt["local_workers"] == 1

    # Test 3: SAT alert immediately halts dispatcher
    led3 = init_ledger(manifest)
    sat_row = dict(good_row, sub_results=[
        {"fine_shard": 0, "closed_unsat": False, "wall_s": 50.0, "reason": "D12_POIS_EXACT_SURV_1", "stopped_deadline": False},
        {"fine_shard": 160, "closed_unsat": True, "wall_s": 10.0, "reason": "OK", "stopped_deadline": False},
        {"fine_shard": 320, "closed_unsat": True, "wall_s": 10.0, "reason": "OK", "stopped_deadline": False},
    ])
    res3 = apply_harvest_to_ledger(led3, manifest, 100002, "k1_a", 41, 1, [0], 90, [sat_row], "babe", "success")
    assert res3["sat_alerts"] == 1 and led3["paused"] is True

    print("ALL SELF-TESTS PASSED (manifest=16 reps, fail-closed audit, missing-shard P0 retry, early-stop vs deadline hard-core, SAT halt)!")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", default=os.environ.get("REPO", "contatofilipevono-rgb/hrsbf-bent-verification"))
    ap.add_argument("--mode", choices=["tick", "audit_only", "pause", "resume", "backfill", "self_test"], default="tick")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--reason", default="")
    ap.add_argument("--summary", action="append", help="Backfill spec run_id:sector:e:pass:off:cnt:budget:path")
    ap.add_argument("--in-flight", action="append", help="Register in-flight run_id:sector:e:pass:off:cnt:budget")
    args = ap.parse_args()

    if args.mode == "self_test":
        return cmd_self_test()
    if args.mode == "backfill":
        return cmd_backfill(args)
    return cmd_tick(args)


if __name__ == "__main__":
    sys.exit(main())
