# `--emit-proof`: zero-trust proof trees for the H(16,4) closers (format `h16-proof-tree/1`)

## Usage

```bash
# class-1 driver
python3 alphaevolve_gen67_fast_class1_closer.py --e 43 --d0 0 --d1 8 --d2 5 --emit-proof proof_e43.json
# e=3 gamma driver (Gen 79/93 sharding flags unchanged)
python3 alphaevolve_gen79_close_e3_gamma.py --eps 0 --z8-idx 0 --d2-idx 0 --emit-proof proof_e3g.json
# independent check (standard library + verify_xl3_witness.py only)
python3 -I verify_h16_proof_tree.py proof_e3g.json
```

The run writes `proof.json` and `proof.json.blobs/<sha256>` files. Each blob is named by its SHA-256, and the verifier checks those names.

Without `--emit-proof`, `_PROOF is None`. Every hook is then a single `is None` test, and every cascade goes through `_cascade`, which calls `spois.s9.run_branch_cascade` with the original arguments. `test_h16_proof_e2e.py` checks this on a real subtree: the logs and checkpoints of the original closer, the patched closer, and the patched closer with the flag are identical, except for `time_s`.

## What the verifier checks

Arithmetic happens in B = F2[x_0..x_110]/(x_i^2+x_i).

A node state is (L, R):
- L is the set of linear facts, kept in RREF. The pivot of each fact is the lowest variable of its reduced form. This is the same canonical rule as `add_linear_rref`, which makes it unique for a given span.
- R is the list of rows, each kept in normal form NF_L.

The verifier never trusts a row it did not compute itself.

| Record | Verifier action |
|---|---|
| `axioms` blob | Linear facts plus rows in the verifier layout (const, x_i, pairs lex, triples lex). Every row must be in NF. The claim is relative to these axioms. |
| `SPLIT` node | k linear forms over the 111 native coordinates. Every rhs in F2^k must be either covered by exactly one entry or refuted by the node's `tower` certificate. |
| `CLOSED` / `NODE` entry | The edge blob is the certifying replay of `run_branch_cascade`: per round, sources are the work rows plus the XL products `x_v * E_j`, and each recorded row is the XOR of the sources in its tag. The verifier recomputes everything (XOR, `x_v *` on rows of degree ≤ 2, NF), adds the derived linear rows to L after checking that they really have degree ≤ 1, and requires the constant 1 or an inconsistent L (CLOSED), or the child state (NODE). For a NODE it also compares the SHA-256 of the rebuilt state with the prover's. |
| `tower` certificate (Z_k) | Items (w, tau): XOR_{i∈w} q_i must equal NF(tau(F_1(x),..,F_k(x))) exactly, with tau quadratic. Every z with tau(z)=1 is then refuted, because under F(x)=z the combination equals 1. This covers the 2^k − n_roots non-roots without 2^k cascades. |
| `XL3_QUAD_DIRECT` | The verifier rebuilds the `xl3_quad_closer` input byte-for-byte from its own quadratic rows (SHA-256 must match) and runs `verify_xl3_witness.verify` on the witness. |
| `OUT_OF_SCOPE` | Declared as covered elsewhere: another shard, a driver-level root not selected in this run, or a skipped root. The verifier lists these. The claim holds on their complement. |
| `OPEN` / `PENDING` / missing | FAIL. |

## Trusted base (not covered by the tree)

1. The axioms, i.e. the system the tree starts from. For example, `sr_3g` = B0_11 root + L_B011 + a14 fiber e=3 + ell0 + mod32 gamma + Poisson (0,64). Building it from the bent conditions is a separate stage. Its rows are recorded and hashed, but they are not derived here.
2. Python's `int` and `zlib`, and the verifier's ~600 lines plus `verify_xl3_witness.py`.

## Known issues the tree makes visible

- `g44.pick_best_branching_subtower`, mode `full_large`, returns `roots_z[:8]` together with `n_roots=cnt`. The closer then visits at most 8 roots and reports `..._ALL_{n_roots}_CLOSED`. With `--emit-proof`, the unvisited roots become cascades from the parent, and they become `OPEN` if s9 does not close them, so the verifier rejects the hole.
- C++FAST (`amortized_macaulay_fast --no-qxl3`) eliminations come with no certificate. With `--emit-proof` they are re-derived by a certifying cascade, and they stay `OPEN` if s9 alone does not close them.
- The B0_11 root system is not reproducible across processes. `DIAGNOSE_V2_STRUCTURE.build_cell_algebraic_system` has wall-clock budgets (`extract_sec`, lines 1228/1246/1276). This does not affect a single proof, because the axioms are recorded. To merge shard proofs, the axioms (or at least their span) and the forms of every shared split must be identical. A merge tool must check this, or the root must be frozen to a file.
