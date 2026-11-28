#!/usr/bin/env python3
"""Merge K=0 coset proof shards after byte-for-byte replay."""
import argparse
import hashlib
import json
from pathlib import Path


ROOT_SHA = "71e50178f909fd6749333ca043eb96b4514a6d77d6dc0c6d0bcf2ea4b8e0c655"
SHARDS = {1: 7, 22: 2, 23: 2, 43: 32}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def save(path, value):
    path.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def check_result(row):
    method = row["method"]
    if method == "open":
        return False
    if method == "cascade_contradiction":
        require(row["reason"], "Missing contradiction reason")
        return True
    require(method == "coset_balance_impossible" and 0 < row["z"] < 256,
            "Invalid coset exclusion")
    witness = row["projection"]
    forms = [int(f, 16) for f in witness["forms_hex"]]
    rank = row["profile"]["rank"]
    require(len(forms) == rank <= 12, "Wrong projection width")
    support = {int(m, 16): c for m, c in witness["signed_characters"].items()}
    span = [0]
    for f in forms:
        require(f not in span, "Dependent projection coordinate")
        span += [m ^ f for m in span]
    require(set(support) <= set(span), "Support exceeds projection")
    coeffs = [(i, support[m]) for i, m in enumerate(span) if m in support]
    hist = [sum(-c if (point & k).bit_count() % 2 else c for k, c in coeffs)
            for point in range(1 << rank)]
    require(hist == witness["signed_sums"] and all(hist), "Coset has a balanced lift or witness mismatch")
    packed = b"".join(n.to_bytes(2, byteorder="little", signed=True) for n in hist)
    require(row["profile"]["histogram_sha256"] == hashlib.sha256(packed).hexdigest(),
            "Independent histogram differs from FWHT")
    return True


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--certs", type=Path, required=True)
    p.add_argument("--downloads", type=Path, required=True)
    p.add_argument("--run-id", type=int, required=True)
    p.add_argument("--caderno", type=Path, required=True)
    args = p.parse_args()
    target = args.certs
    source = json.loads((target / "k0_recert_source.json").read_text())
    manifest = json.loads((target / "k0_gaps_manifest.json").read_text())
    changed = {}
    for eta, num_shards in SHARDS.items():
        shards = sorted((s for s in source["pending"] if s["eta_rep"] == eta),
                        key=lambda s: s["lo"])
        expected_root = shards[0]["fix_sha256"]
        cursor, opened = 0, []
        for s in shards:
            leaves = [l["rb"] for l in s["open_survivors"]]
            require(s["root_sha256"] == ROOT_SHA and s["fix_sha256"] == expected_root
                    and s["eta_free_hex"] == shards[0]["eta_free_hex"]
                    and s["fix_forms_hex"] == shards[0]["fix_forms_hex"] and s["lo"] == cursor
                    and s["hi"] - cursor == s["covered_branches"] == s["verified_subst_branches"]
                    == s["direct_closed"] + s["rescued_closed"] + len(leaves)
                    and len(set(leaves)) == len(leaves)
                    and all(cursor <= rb < s["hi"] for rb in leaves), "Source coverage mismatch")
            cursor = s["hi"]
            opened.extend(leaves)
        require(cursor == 1 << len(shards[0]["fix_forms_hex"]), "Incomplete primary coverage")
        existing_summary = target / f"progress_k0_eta{eta:02d}.json"
        previous = json.loads(existing_summary.read_text())
        algebraic = previous["second_level_certificates"]
        covered = set(map(int, algebraic))
        coset = {}
        for shard in range(num_shards):
            stem = f"k0-coset-cert-eta{eta}-s{shard}"
            folder = args.downloads / stem
            original, replay = folder / "cert.json", folder / "replayed.json"
            if not original.is_file() or not replay.is_file():
                continue
            content = original.read_bytes()
            require(content == replay.read_bytes(), "Proof replay differs")
            rows = json.loads(content)
            fingerprint = rows.pop("sha256")
            require(fingerprint == hashlib.sha256(json.dumps(rows, sort_keys=True).encode()).hexdigest(),
                    "Shard hash mismatch")
            selection = sorted(opened)[shard::num_shards]
            require(rows["eta_rep"] == eta and rows["shard"] == shard and rows["shards"] == num_shards
                    and rows["root_sha256"] == ROOT_SHA and rows["fix_sha256"] == expected_root
                    and rows["verify_subst"] is True and rows["conditional_on"] == "C5"
                    and rows["selected"] == selection and [l["rb"] for l in rows["results"]] == selection,
                    "Shard replay fails selected coverage")
            closed = [r["rb"] for r in rows["results"] if check_result(r)]
            require(sorted(set(selection) - set(closed)) == rows["open_survivors"],
                    "Shard lists divergent survivors")
            if closed:
                name = f"cert_k0_coset_eta{eta:02d}_s{shard:02d}.json"
                (target / name).write_bytes(content)
                for rb in closed:
                    coset[rb] = name
        remaining = sorted(set(opened) - covered - set(coset))
        previous.update(coset_certificates=coset, coset_run=args.run_id, open_survivors=remaining)
        save(existing_summary, previous)
        if not remaining:
            save(target / f"cert_k0_eta{eta:02d}.json", previous)
            if eta not in manifest["closed"]:
                manifest["closed"].append(eta)
        changed[eta] = {"first_level_open": len(opened), "algebraic": len(covered),
                        "coset": len(coset), "open": len(remaining)}
    manifest["closed"].sort()
    manifest["pending"] = sorted(set(SHARDS) - set(manifest["closed"]))
    manifest["pending_leaves"] = {eta: row["open"] for eta, row in changed.items() if row["open"]}
    manifest["coset_run"] = args.run_id
    manifest["status"] = "PARTIAL_RECERTIFICATION" if manifest["pending"] else "COMPLETE_RECERTIFICATION"
    save(target / "k0_gaps_manifest.json", manifest)
    save(target / "k0_coset_rollup.json", changed)
    anchor = "### Censo polar e eliminação afim em B0_00, e=0"
    start = "<!-- k0-coset-progress:start -->"
    end = "<!-- k0-coset-progress:end -->"
    lines = [
        start,
        "#### Certificação por balanceamento de cosets em K=0",
        "",
        r"Somar as autocorrelações nas translações diagonais dá \(\sum_z G_z^2=2^{16}\) para uma função bent. Como a diagonal é nula na carta física, \(G_0=2^8\), e todos os outros \(G_z\) precisam ser zero. Reduzimos cada caráter pelas equações afins verificadas da folha e enumeramos o quociente exato. A reprodução compara a FWHT com os somatórios calculados diretamente em levantamentos afins.",
        "",
        f"A recertificação C5 cobre **{len(manifest['closed'])}/9** lacunas.",
        "",
        "| Representante | Folhas abertas no primeiro nível | Fechadas por cascata e MinRank | Fechadas pelo teste de coset | Restantes |",
        "|---|---:|---:|---:|---:|",
    ]
    for eta, row in changed.items():
        lines.append(f"| {eta} | {row['first_level_open']} | {row['algebraic']} | {row['coset']} | {row['open']} |")
    lines += [
        "",
        "Uma folha pode ter certificado pelas duas vias. As restantes são calculadas pela união das coberturas.",
        f"[Execução {args.run_id}](https://github.com/contatofilipevono-rgb/hrsbf-bent-verification/actions/runs/{args.run_id}) · [Manifesto](../2026_11_17_h16_c99_carbon_hard/certs/k0_gaps_manifest.json)",
        end,
        "",
        "",
    ]
    caderno = args.caderno.read_text(encoding="utf-8")
    require(anchor in caderno, "Missing caderno section")
    if start in caderno:
        before, after = caderno.split(start, 1)
        caderno = before + after.split(end, 1)[1].lstrip("\n")
    caderno = caderno.replace(anchor, "\n".join(lines) + anchor, 1)
    args.caderno.write_text(caderno, encoding="utf-8")
    if not manifest["pending"]:
        # Retain the archived legacy data and bind the current K=0 verdict to certs alone.
        manifest.pop("legacy_manifest", None)
        manifest["certificates"] = {eta: f"cert_k0_eta{eta:02d}.json" for eta in manifest["closed"]}
        save(target / "k0_gaps_manifest.json", manifest)
    print(json.dumps(changed, sort_keys=True))


if __name__ == "__main__":
    main()
