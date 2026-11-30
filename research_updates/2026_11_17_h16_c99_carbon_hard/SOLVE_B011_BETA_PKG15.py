"""Revalidate compact pkg15 beta cuts on the solver's exact affine fibre."""
import base64
import hashlib
import json
from pathlib import Path
import zlib

import numpy as np

import SOLVE_B011_CLASS2_CLASS3A as engine
from SOLVE_B011_BETA_W12 import lift_low

DATA = Path(__file__).with_name("b011_pkg15_beta_compact.b64")
PAYLOAD_SHA256 = "803acca499723bfd2c9f80bce37c11b6b50af103874ce704bc3823182611f969"
JOINT = {0x11, 0x33, 0x55, 0x77}


def translate(forms, pivots):
    translated, origin = [], 0
    for i, form in enumerate(forms):
        mask = int(form, 16)
        rhs = 0
        for p, (row, bit) in pivots.items():
            if mask >> p & 1:
                mask ^= row
                rhs ^= bit
        translated.append(mask)
        origin |= rhs << i
    return translated, origin


def projected_words(points, forms, pivots, offset):
    words = np.full(len(points), offset, dtype=np.int32)
    for j, form in enumerate(forms):
        value = np.zeros(len(points), dtype=np.int32)
        for i, p in enumerate(sorted(pivots)):
            if form >> p & 1:
                value ^= (points >> i) & 1
        words ^= value << j
    return np.unique(words)


def load_cuts(e, profile, env, state, targets):
    source = zlib.decompress(base64.b64decode(DATA.read_bytes()))
    engine.require(hashlib.sha256(source).hexdigest() == PAYLOAD_SHA256, "Wrong pkg15 payload digest")
    payload = json.loads(source)
    key = f"{e}:{'beta' if profile in {'h8', 'h4', 'h5'} else profile}"
    entry = payload["cases"][key]
    _, _, _, tables = engine.image(env, state, (1, 255))
    report = {"package_sha256": payload["source_zip_sha256"],
              "member_sha256": entry["member_sha256"], "groups": []}
    local, joint = [], []
    for zs, raw_forms, polynomials in entry["blocks"]:
        forms, offset = translate(raw_forms, state["_lin_pivs"])
        count = len(polynomials)
        item = {"cosets": zs, "rows": count}
        report["groups"].append(item)
        if set(zs) <= JOINT:
            joint.extend(set(p) for p in lift_low(polynomials, forms, offset))
            item["audit"] = "exact degree-three fibred-join membership"
            continue
        engine.require(len(zs) == 1 and zs[0] in tables, "Unsupported pkg15 scope")
        z = zs[0]
        pivots = engine.coordinates(set(tables[z][1]) | set(forms))
        item["joint_rank"] = len(pivots)
        if len(pivots) > 18:
            item["skipped"] = True
            continue
        spectrum = engine.projected_spectrum(tables[z][1], pivots)
        image = projected_words(np.flatnonzero(spectrum == targets[z]), forms, pivots, offset)
        verified = []
        for polynomial in polynomials:
            result = np.zeros(len(image), dtype=np.bool_)
            for term in polynomial:
                result ^= (image & term) == term
            if not np.any(result):
                verified.append(polynomial)
        local.extend(set(p) for p in lift_low(verified, forms, offset))
        item.update(admissible=len(image), accepted=len(verified), rejected=count-len(verified),
                    image_sha256=engine.digest(image.tolist()))
    return local, joint, report
