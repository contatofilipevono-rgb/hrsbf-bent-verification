import json
from math import comb
import time
from pathlib import Path

import alphaevolve_gen79_close_e3_gamma as g79
import alphaevolve_gen59_claude_adr_leaf91_sieve as g59
import alphaevolve_gen66_bilinear_pencil_syzygy as g66
import one_bit_cuts as cuts

CUT = 0x415ee7f0221ebb66d98d00000000


def audit(tag, sr, env, libs, lib_fast, cpp_bin, **kwargs):
    g = g79
    tbl, lib9 = env['tbl'], libs[1]
    cascade = g.spois.s9.run_branch_cascade

    def specialize(state, equations):
        return cascade(lib9, state['_buf'], state['_quad_ids'], state['_cub_ids'],
                       state['_lin_pivs'], equations, tbl, max_xl_rounds=80,
                       verify_subst=False)

    print('Input:', tag, g.ssig.state_sig(sr), flush=True)
    print('Pre-cut tower:', g.g44.pick_best_branching_subtower(sr, tbl, lib_fast)[1] is not None, flush=True)
    clock = time.perf_counter()
    active, matrices = cuts.polar_matrices(sr, tbl)
    extraction_s = time.perf_counter() - clock
    expected_active, dim, _, expected_matrices, common_rad, _, _ = g59.extract_polar_and_dr(sr, tbl)
    assert active == expected_active and matrices == expected_matrices
    canonical_cut, offset = CUT, 0
    for pivot, (equation, rhs) in sr['_lin_pivs'].items():
        if (canonical_cut >> pivot) & 1:
            canonical_cut ^= equation
            offset ^= rhs
    local_cut = sum(((canonical_cut >> v) & 1) << i for i, v in enumerate(active))
    assert local_cut and canonical_cut == sum(1 << active[i] for i in cuts.bits(local_cut))
    print('LOCAL', hex(local_cut), 'offset', offset, 'dim', dim, 'common radical', len(common_rad),
          'polar extract secs', extraction_s, flush=True)
    clock = time.perf_counter()
    fast_candidates = list(cuts.polar_cuts(matrices, clock + max(0, .95 - extraction_s)))
    print('FAST POLAR', len(fast_candidates), 'candidate normals, target witness',
          next((inds for normal, inds in fast_candidates if normal == local_cut), None),
          's', time.perf_counter()-clock+extraction_s, flush=True)
    clock = time.perf_counter()
    polar_witness = next((inds for normal, inds in cuts.polar_cuts(matrices, clock + 15, max_weight=3)
                          if normal == local_cut), None)
    print('LOCAL polar target witness', polar_witness, 'secs', time.perf_counter()-clock, flush=True)
    cb_bin = cpp_bin.with_name(cpp_bin.name.replace('amortized_macaulay', 'change_basis'))
    clock = time.perf_counter()
    mons, data, (z, y, u), nq, nc, zyu = g66.transform_state_to_zyu(sr, tbl, cb_bin, with_basis=True)
    cut_zyu = sum(((local_cut & v).bit_count() & 1) << i for i, v in enumerate(zyu))
    print('PENCIL ZYU', (z, y, u), 'normal', hex(cut_zyu), 'transform s', time.perf_counter()-clock, flush=True)
    if cut_zyu and cut_zyu.bit_length() <= z and u:
        forbidden, strict, cols = cuts.pencil_columns(mons, data, (z, y, u), nq)
        for kind, constraints in (('strict', forbidden+strict), ('Gen73_Z_slice', forbidden)):
            w = cuts.exact_pencil_witness(cut_zyu, constraints, cols, z, u)
            print('PENCIL witness', kind, hex(w) if w else None, flush=True)
            if u <= 8:
                started = time.perf_counter()
                row_masks = g.h.annihilator(constraints, nc)
                matrices = cuts.pack_pencil_rows(cols, row_masks)
                ranked, complete = cuts.small_u_pencil_cuts(matrices, z, u, started + 1)
                print('PENCIL ranked', kind, 'span', len(cuts.basis(matrices)),
                      'target gain', dict(ranked).get(cut_zyu), 'complete', complete,
                      's', time.perf_counter()-started, flush=True)
    result = []
    for bit in (0, 1):
        child = specialize(sr, [(CUT, bit)])
        _, tower = g.g44.pick_best_branching_subtower(child, tbl, lib_fast)
        if not tower:
            print('Bit', bit, 'no tower,', g.ssig.state_sig(child), flush=True)
            continue
        if tower['n_roots'] != len(tower['roots']):
            raise RuntimeError('Refusing to replay a truncated root list')
        print('Bit', bit, 'signature', g.ssig.state_sig(child), 'tower', tower['z_dim'], list(tower['roots']), flush=True)
        for root in tower['roots']:
            eqs = g.engine.point_to_extra_lin_eqs(root, tower['z_dim'], tower['P_proj'], tower['f_act'])
            leaf = specialize(child, eqs)
            sig = g.ssig.state_sig(leaf)
            entry = {'bit': bit, 'root': int(root), 'sig': sig}
            if sig['closed']:
                entry['status'] = 's9_unsat'
            elif sig['cubs'] == 0:
                entry['status'] = 'quadratic'
                d, q = int(sig['dim']), int(sig['quads'])
                entry['xl3_eligible'] = d <= 64 and q > 0 and d*q >= int(0.98*sum(comb(d, i) for i in range(4)))
            else:
                _, nxt = g.g44.pick_best_branching_subtower(leaf, tbl, lib_fast)
                entry['status'] = 'subtower' if nxt else 'no_subtower'
                if nxt:
                    entry['next_dim'] = int(nxt['z_dim'])
                    entry['next_roots'] = int(nxt['n_roots'])
            print(entry, flush=True)
            result.append(entry)
            Path('z4_replay.json').write_text(json.dumps(result, indent=2))
            del leaf
        del child
    return {'closed_unsat': False, 'reason': 'audit', 'roots': result}


g79.g67.recurse_close_fast = audit
g79.main()
