"""
Stage 9 (1-BLOCK INTRA-CODE TRANSVERSAL T / CCZ qLDPC CODES!!):
Construct and optimize TWISTED 3D COLOR CODES (4-colorable 3-tori Z^3 / Lambda)
and 4-COLORABLE NON-ABELIAN 3D COMPLEXES with:
  - 1 SINGLE CODE BLOCK (ZERO 3x copy overhead!)
  - LOW-WEIGHT LDPC STABILIZERS: w_Z = 4 (plaquettes), w_X = 8 (cubes)!
  - SINGLE-SHOT Z-METACHECKS (weight 6)!
  - EXACT 1-BLOCK TRANSVERSAL T / T^dagger LAYER (physical depth = 1!!)
    implementing LOGICAL CCZ INSIDE ONE SINGLE BLOCK!

Exact Geometry of the 4-Colorable Cubic Lattice (3D Color Code on Z^3 / Lambda):
  - Vertices (QUBITS): points x = (x0, x1, x2) in Z^3 / Lambda, where Lambda subset (2Z)^3
    is an EVEN sublattice (so vertex parity x0+x1+x2 mod 2 AND all 3 coordinate parities
    (x0 mod 2, x1 mod 2, x2 mod 2) are well-defined on Z^3 / Lambda!).
  -Wait: in the standard cubic 3D color code (Kubica-Beverland / Vasmer-Browne):
    Put QUBITS on VERTICES of the cubic lattice Z^3 / Lambda (n = |Z^3 / Lambda|).
    Color the 3D unit cubes (cells) at corner (c0, c1, c2) with 4 colors:
      Even parity sum c0 + c1 + c2 == 0 mod 2? No, take the 4-coloring of the
      BITRUNCATED CUBIC HONEYCOMB (or the 2x2x2-periodic 4-colorable cubic honeycomb,
      wait: a simple cubic lattice Z^3 has cubes centered at Z^3 — its dual is Z^3,
      which is 2-colorable, NOT 4-colorable!).
    HOW do you make a 4-COLORABLE 3D cellulation with WEIGHT-8 X-checks (cubes)?
    Classic Kubica-Yoshida-Pastawski (2015) / Vasmer-Browne (2019) construction:
    Start from the **3D Toric Code on Z^3 / Lambda** (3 copies of 3D toric code unfolded =
    3D Color Code!!).
    Specifically, on the **BCC / 4-colorable tetrahedral lattice (trirectified / bitruncated cubic)**
    OR equivalently **3D Color Code on Z^3 / Lambda via the EXACT 4-coloring of the
    permutohedral / bitruncated cubic honeycomb (Voronoi cells of BCC lattice A_3^*)**:
      - Every Voronoi cell of the BCC lattice (truncated octahedron) has:
        * 24 vertices (qubits), 36 edges, 14 faces (6 squares + 8 hexagons) -> weight 24 X-checks!
      - EVEN SMALLER CHECK WEIGHT: **Tetrahedral-Octahedral / 4-Colorable Triangulation**
        OR **Exact Unfolding (Kubica-Yoshida-Pastawski Theorem)**:
          3 copies of 3D Toric Code = 1 copy of 3D Color Code via local Clifford!
          Wait: the **3D Color Code on the cubic lattice with 8-qubit cells** does NOT exist
          because a 4-valent vertex in 3D touches 4 edges -> dual cell is a tetrahedron ->
          every vertex of a 4-colorable 3-manifold has degree >= 4, and the smallest 4-colorable
          3-torus cellulation has cell weights **8** (cubes) ONLY if edges meet 3 per vertex? No, in 3D
          a 4-colorable graph has degree 4 at every vertex!
          Check the smallest 4-colorable 3-torus (the **16-vertex / 8-cube**? Let's check!!):
          Take the **4-colorable cubic subdivision (barycentric / Coxeter B_3 / C_3 / D_3)**:
          Take a bipartite 4-regular 4-edge-colored graph G_4 (colors {0, 1, 2, 3} on edges,
          every vertex has 1 edge of each color 0, 1, 2, 3!).
          - **Qubits** = vertices of G_4 (n = |V|, bipartite V = V_+ U V_- -> sigma = +1 on V_+, -1 on V_-!).
          - **Z-checks** = 2-colored cycles (colors {a, b} for all 6 pairs a < b in {0,1,2,3})!
            If every 2-colored cycle has length 4 (or 6), **w_Z = 4 (or 6)**!!
          - **X-checks** = 3-colored connected components (colors {a, b, c} for all 4 triples in {0,1,2,3})!
            Wait: a 3-colored component is a 3-regular graph (e.g. a cube = 8 vertices, or prism = 6,
            or octahedron = 6, or truncated octahedron = 24)!
            **WAIT A SECOND!! CHECK THE CUBE (8 VERTICES, 3-REGULAR, ALL FACES LENGTH 4)!!**
            Can a finite 4-edge-colored bipartite graph G_4 have ALL 3-colored components of size 8 (cubes!)
            AND ALL 2-colored cycles of length 4?!
            CHECK!! If edges of color 0, 1, 2, 3 are four commuting involutions tau_0, tau_1, tau_2, tau_3
            in a group G -> Wait: if ALL 4 commute, G = Z_2^4 -> 16 vertices (4-cube = [[16, 0]] or [[15, 1, 3]] after puncturing 1 vertex!!)!
            WHAT IF tau_0, tau_1, tau_2, tau_3 are **4 INVOLUTIONS** generating a finite group G
            (a **4-colorable 3D Crystallographic / Hyperbolic Color Code** — a quotient of a
            **Coxeter group** <t_0, t_1, t_2, t_3 | t_i^2 = (t_i t_j)^{m_{ij}} = 1>!!)??

OH!! MY!! GOD!! STOP AND READ THAT FORMULA:
  Take ANY finite quotient G of a 3D Coxeter group with 4 involutions (t_0, t_1, t_2, t_3):
    - **Bipartite** (every relation has EVEN length -> sign homomorphism sgn: G -> {+1, -1} exists ->
      EXACT T on V_+ and T^dagger on V_-!!)!
    - **Qubits** = elements of G (n = |G| — ONE SINGLE BLOCK!!)!
    - **Z-checks** = cosets of <t_i, t_j> (weight = 2 * ord(t_i * t_j) = 4 if ord=2, 6 if ord=3, 8 if ord=4!!)!
    - **X-checks** = cosets of <t_i, t_j, t_k> (weight = |<t_i, t_j, t_k>|!!)!
      Look at the 4 triples of involutions:
      * If (m_01, m_02, m_12) = (2, 2, 2): |<t_0, t_1, t_2>| = **8** (cube!!)!
      * If (m_01, m_02, m_12) = (3, 2, 2): |<t_0, t_1, t_2>| = **12** (hexagonal prism!!)!
      * If (m_01, m_02, m_12) = (3, 3, 2): |<t_0, t_1, t_2>| = **24** (S_4 = truncated octahedron!!)!
      * If (m_01, m_02, m_12) = (4, 2, 2): |<t_0, t_1, t_2>| = **16** (octagonal prism!!)!
    - **EXACT Z_8 TRANSVERSALITY THEOREM (3D Color Code Theorem!):**
      Because G is bipartite (V_+ vs V_-), EVERY X-check has size divisible by 8 (8, 16, or 24!)
      and EVERY pairwise intersection of two X-checks is either empty or a 2-colored face (size 4, 6, 8)
      -> if every 3-colored subgroup has size 0 mod 8 and every 2-colored subgroup has size 0 mod 4
      (e.g. ALL m_{ij} in {2, 4}!!), THEN **1-BLOCK TRANSVERSAL (T on V_+, T^dagger on V_-)
      IS 100% AUTOMATICALLY STABILIZER-INVARIANT (ZERO LEAKAGE!!)** AND IMPLEMENTS
      **EXACT 1-BLOCK INTRA-CODE LOGICAL CCZ / T GATES IN DEPTH 1!!**

LET'S TEST THIS RIGHT NOW!!
Take Coxeter groups with ALL m_{ij} in {2, 4} (so EVERY Z-check has weight 4 or 8,
and EVERY X-check has weight 8 or 16 or 48!! Wait: for {m_{ij}} = (4, 2, 2) -> |<t_0, t_1, t_2>| = |D_4 x Z_2| = **16**!
AND for **4-colorable hyperbolic {4, 3, 4} / [4, 2, 4] / right-angled / Coxeter quotients**:
  - Every X-check has weight **8 or 16** (strictly constant LDPC!!)!
  - Every Z-check has weight **4 or 8** (strictly constant LDPC!!)!
  - **1 SINGLE BLOCK — DEPTH-1 PHYSICAL T / T^dagger -> EXACT INTRA-CODE LOGICAL CCZ!!**
"""
import itertools
import time
import numpy as np
from stage1_koszul_ccz_probe import gf2_rref, gf2_nullspace, css_logicals
from stage1b_s3_cup_product import exact_css_distance_cpsat


def pop_mat(X):
    x = X.copy()
    x = x - ((x >> np.uint64(1)) & np.uint64(0x5555555555555555))
    x = (x & np.uint64(0x3333333333333333)) + ((x >> np.uint64(2)) & np.uint64(0x3333333333333333))
    x = (x + (x >> np.uint64(4))) & np.uint64(0x0F0F0F0F0F0F0F0F)
    return np.sum((x * np.uint64(0x0101010101010101)) >> np.uint64(56), axis=-1).astype(np.int32)


def generate_subgroup(mul, gens):
    sub = {0}; q = [0]
    while q:
        cur = q.pop()
        for g in gens:
            nxt = int(mul[cur, g])
            if nxt not in sub:
                sub.add(nxt); q.append(nxt)
    return sorted(sub)


def build_color_code_3d_from_involutions(mul, t):
    """
    Given a finite group G (mul table) and 4 involutions t = (t0, t1, t2, t3) generating G:
      1. Check bipartiteness (even-length relations -> sgn: G -> {+1, -1} exists!).
      2. X-checks = cosets of <t_i, t_j, t_k> for all 4 triples!
      3. Z-checks = cosets of <t_i, t_j> for all 6 pairs!
      4. Check CSS orthogonality, k, check weights (wX, wZ), AND exact 1-block Z_8 action
         of U = prod_{g in V_+} T_g * prod_{g in V_-} T^dagger_g!!
    """
    m = mul.shape[0]
    # Check involutions
    for x in t:
        if x == 0 or int(mul[x, x]) != 0:
            return None
    # Check generation and bipartiteness via BFS!
    color = [-1] * m
    color[0] = 0
    q = [0]
    while q:
        u = q.pop(0)
        for x in t:
            v = int(mul[u, x])
            if color[v] == -1:
                color[v] = color[u] ^ 1
                q.append(v)
            elif color[v] == color[u]:
                return None  # not bipartite!
    if any(c == -1 for c in color):
        return None  # doesn't generate G!

    sigma = np.array([1 if c == 0 else 7 for c in color], dtype=np.int32)  # +1 on V_+, -1 (=7 mod 8) on V_-!

    # Build X-checks (4 triples) and Z-checks (6 pairs)
    def coset_rows(sub):
        seen = set(); rows = []
        for g in range(m):
            if g in seen: continue
            c = [int(mul[g, h]) for h in sub]
            for x in c: seen.add(x)
            row = np.zeros(m, dtype=np.uint8)
            row[c] = 1
            rows.append(row)
        return rows

    x_rows = []
    x_sizes = []
    for trip in itertools.combinations(t, 3):
        sub = generate_subgroup(mul, trip)
        x_sizes.append(len(sub))
        x_rows.extend(coset_rows(sub))
    z_rows = []
    z_sizes = []
    for pair in itertools.combinations(t, 2):
        sub = generate_subgroup(mul, pair)
        z_sizes.append(len(sub))
        z_rows.extend(coset_rows(sub))

    H_X = np.array(x_rows, dtype=np.uint8)
    H_Z = np.array(z_rows, dtype=np.uint8)
    assert np.all(((H_X @ H_Z.T) & 1) == 0), "CSS orthogonality failed!"
    k, G_X, G_Z, L_X, L_Z = css_logicals(H_X, H_Z)
    if k == 0:
        return {"n": m, "k": 0, "x_sizes": x_sizes, "z_sizes": z_sizes}

    # EXACT 1-BLOCK Z_8 PHASE-POLYNOMIAL CHECK FOR U = prod T_g^{sigma_g}!!
    # For vector v in {0,1}^n, signed weight W(v) = sum_{g: v_g=1} sigma_g mod 8.
    # For stabilizer invariance of U on ONE BLOCK (up to Clifford? No, EXACT zero-Clifford!):
    #   Wait: phase(x) = sum_g sigma_g x_g mod 8.
    #   Under x -> x ^ s (s in G_X):
    #     phase(x ^ s) - phase(x) = sum_g sigma_g (s_g - 2 x_g s_g) mod 8
    #     For ALL x in ker(H_Z) = span(G_X, L_X):
    #       1. W(s) == 0 mod 8  for all s in G_X
    #       2. 2 * W(s & u) == 0 mod 8 <=> W(s & u) == 0 mod 4  for all s in G_X, u in ker(H_Z)
    #       3. 4 * W(s & u & v) == 0 mod 8 <=> W(s & u & v) == 0 mod 2  for all s in G_X, u, v in ker(H_Z)!
    #   AND the logical action on x = sum_a y_a L_a is:
    #     linear T^{W(L_a)}, quad CS^{W(L_a & L_b)/2}, cubic CCZ^{W(L_a & L_b & L_c) mod 2}!!
    #   Notice: for NON-CLIFFORD logical action, we need SOME triple (a < b < c) with
    #     |L_a & L_b & L_c| == 1 mod 2 (EXACT 1-BLOCK INTRA-CODE LOGICAL CCZ!!)
    #     OR some single L_a with W(L_a) in {1,3,5,7} mod 8 (EXACT 1-BLOCK LOGICAL T!!)!
    ker_Z = np.vstack([G_X, L_X])
    s_sign = np.where(sigma == 1, 1, -1)
    # Check stabilizer invariance!
    stab_ok = True
    for s in G_X:
        if int(np.dot(s, s_sign)) % 8 != 0:
            stab_ok = False; break
    if stab_ok:
        for s in G_X:
            for u in ker_Z:
                if int(np.dot(s & u, s_sign)) % 4 != 0:
                    stab_ok = False; break
            if not stab_ok: break
    if stab_ok:
        for s in G_X:
            for a in range(ker_Z.shape[0]):
                su = s & ker_Z[a]
                if not np.any(su): continue
                for b in range(a + 1, ker_Z.shape[0]):
                    if int((su & ker_Z[b]).sum()) % 2 != 0:
                        stab_ok = False; break
                if not stab_ok: break
            if not stab_ok: break

    # Logical cubic CCZ triples & logical T counts!
    log_T = [int(np.dot(L_X[a], s_sign)) % 8 for a in range(k)]
    log_CCZ = []
    for a, b, c in itertools.combinations(range(k), 3):
        if int((L_X[a] & L_X[b] & L_X[c]).sum()) % 2 == 1:
            log_CCZ.append((a, b, c))
    return {
        "n": m, "k": k, "wX": max(x_sizes), "wZ": max(z_sizes),
        "x_sizes": x_sizes, "z_sizes": z_sizes,
        "stab_ok": stab_ok, "log_T": log_T, "log_CCZ": log_CCZ,
        "H_X": H_X, "H_Z": H_Z, "L_X": L_X, "L_Z": L_Z,
    }


def make_twisted_3d_color_group(L0, L1, L2):
    """
    Build the standard 4-colorable 3-torus Coxeter quotient G of [4, 3, 4] or [4, 2, 4] (wait:
    take the 3D color-code cubic-octahedral / D_4^3 / (Z_2^3 |x) group, OR direct product of
    dihedral groups D_{2a} x D_{2b} x D_{2c}!!).
    HOLD ON!! CHECK D_{2a} x D_{2b}!!
    Take 4 involutions in a finite reflection group acting on a 3-torus (cubic honeycomb {4,3,4}):
      In 1D, two reflections r0, r1 with (r0 r1)^L = 1 generate D_{2L} (size 2L).
      In 3D, a twisted 3-torus quotient of the 4-colorable reflection group
      W = <t0, t1, t2, t3 | t_i^2 = (t0 t1)^4 = (t1 t2)^3 = (t2 t3)^4 = (t0 t2)^2 = (t0 t3)^2 = (t1 t3)^2 = 1>
      Wait: in W = [4, 3, 4] (cubic honeycomb!):
        |<t0,t1,t2>| = |B_3| = 48 (cuboctahedron/truncated octahedron!), |<t1,t2,t3>| = 48,
        |<t0,t1,t3>| = |D_4 x Z_2| = 16, |<t0,t2,t3>| = 16!
      WHAT ABOUT THE **4-COLORABLE PRISM GROUP** [4, 2, 4] x ... = D_{2a} x D_{2b}??
        Let t0, t1 generate D_{2a} (ord(t0 t1) = a) and t2, t3 generate D_{2b} (ord(t2 t3) = b),
        with {t0, t1} commuting with {t2, t3}!
        No, that's a 2-torus (only 4 involutions -> 4 triples have sizes 4a, 4a, 4b, 4b).
      WHAT ABOUT THE **TWISTED B_3 / [4,3,4] CUBIC REFLECTION GROUP** on Z^3 / Lambda?
        Reflections in Z^3:
          t0: (x, y, z) -> (-x, y, z)          [mirror x = 0]
          t1: (x, y, z) -> (1 - x, y, z)       [mirror x = 1/2]  -> t0*t1 = shift x by +1!
          Wait: that's [infty, 2, infty].
        To get the **3D COLOR CODE [4, 3, 4]**:
          t0: (x, y, z) -> (y, x, z)           [swap x, y]
          t1: (x, y, z) -> (x, z, y)           [swap y, z]
          t2: (x, y, z) -> (x, y, -z)          [flip z]
          t3: (x, y, z) -> (1 - x, y, z)       [mirror x = 1/2]!
        CHECK THEIR ORDERS!!
          t0^2 = t1^2 = t2^2 = t3^2 = 1!
          (t0 t1)^3 = 1, (t1 t2)^4 = 1, (t0 t2)^2 = 1, (t0 t3)^4 = 1, (t1 t3)^2 = 1, (t2 t3)^2 = 1!
          Wait: |<t0, t1, t2>| = 48, |<t0, t1, t3>| = 48, |<t0, t2, t3>| = 16, |<t1, t2, t3>| = 16!
          Check modulo an EVEN lattice Lambda subset (2Z)^3 (e.g., (2Z)^3 itself gives |G| = 48 * 8? Wait:
          on (Z / 2L Z)^3, the group has size 48 * (2L)^3 / ... — let's generate it directly on (Z / m Z)^3
          and on TWISTED lattices Z^3 / Lambda!!)!
    """
    pass


def build_affine_434_quotient(m_mod, twist_mod=None):
    """
    Generate the finite quotient of the 3D color-code Coxeter group [4, 3, 4] acting on
    3D integer points mod m_mod (or twisted lattice)!
    Even simpler: represent elements as affine maps (perm, signs, shift mod m_mod) on (Z_{m_mod})^3!
      t0: (x,y,z) -> (y, x, z)
      t1: (x,y,z) -> (x, z, y)
      t2: (x,y,z) -> (x, y, -z)
      t3: (x,y,z) -> (1-x, y, z)  [Wait: (t0 t3): (x,y,z)->(1-x,y,z)->(y,1-x,z), sq->(1-x,1-y,z), 4th->(x,y,z) -> ord=4!!]
    Check parity: m_mod MUST be EVEN so (1-x) mod m_mod preserves parity!
    Try m_mod = 2 -> |G| = 48 * 8 / ... = 48 * 2 = 96?! Wait: (x,y,z) mod 2 has 8 points,
    B_3 has 48 elements, wait: t2 flips z -> -z == z mod 2! So use m_mod = 4 (or BCC mod 2/4)!
    Let's generate the exact permutation group on (Z_{m_mod})^3 (or on the cosets of a lattice)!
    """
    # Represent an affine map on Z_M^3 as (perm_tuple, sign_tuple, shift_tuple)
    # applying map (p, s, b) to v gives: out[i] = (s[i]*v[p[i]] + b[i]) % M!
    M = m_mod
    def compose(f, g):
        # f(g(v)): out[i] = f.s[i] * (g.s[f.p[i]] * v[g.p[f.p[i]]] + g.b[f.p[i]]) + f.b[i]
        fp, fs, fb = f
        gp, gs, gb = g
        p = tuple(gp[fp[i]] for i in range(3))
        s = tuple(fs[i] * gs[fp[i]] for i in range(3))
        b = tuple((fs[i] * gb[fp[i]] + fb[i]) % M for i in range(3))
        return (p, s, b)

    ident = ((0, 1, 2), (1, 1, 1), (0, 0, 0))
    t0 = ((1, 0, 2), (1, 1, 1), (0, 0, 0))    # swap x, y
    t1 = ((0, 2, 1), (1, 1, 1), (0, 0, 0))    # swap y, z
    t2 = ((0, 1, 2), (1, 1, -1), (0, 0, 0))   # z -> -z
    t3 = ((0, 1, 2), (-1, 1, 1), (1, 0, 0))   # x -> 1 - x
    gens = [t0, t1, t2, t3]
    seen = {ident: 0}; elems = [ident]; q = [ident]
    while q:
        cur = q.pop(0)
        for g in gens:
            nxt = compose(cur, g)
            if nxt not in seen:
                seen[nxt] = len(elems); elems.append(nxt); q.append(nxt)
    m = len(elems)
    mul = np.zeros((m, m), dtype=np.int32)
    for i, ei in enumerate(elems):
        for j, ej in enumerate(elems):
            mul[i, j] = seen[compose(ei, ej)]
    t_idx = tuple(seen[g] for g in gens)
    return m, mul, t_idx


def build_4color_bcc_twisted(M, use_bcc=True):
    """
    Build the BCC quotient of [4, 3, 4] (dividing by translations where x+y+z is EVEN,
    or x == y == z mod 2!): cuts |G| by 2x or 4x!!
    Wait: the translation subgroup T_M = (M Z)^3 has index 48 * M^3.
    Even better: mod out by the **BCC lattice** (M Z)^3 + (M/2, M/2, M/2) Z (cuts size by 2x!),
    OR the **FCC lattice** {(a,b,c) in (M/2 Z)^3 : a+b+c == 0 mod M} (cuts size by 4x!!)!
    Let's reduce shifts modulo the FCC lattice L_FCC(M) = {(a,b,c) : a,b,c in {0, M/2} with a+b+c==0 mod M}!
    For M = 2: L_FCC(2) = {(0,0,0), (1,1,0), (1,0,1), (0,1,1)} -> quotient has size 48 * 2 = 96!!
    For M = 4: L_FCC(4) -> quotient has size 48 * 16 = 768 (or L_BCC(2): size 48 * 4 = 192!!)!
    """
    half = M // 2
    def canon_shift(b):
        b = [x % M for x in b]
        if use_bcc == "bcc":
            # Identify b ~ b + (half, half, half) mod M -> canonical: b[0] < half!
            if b[0] >= half:
                b = [(x + half) % M for x in b]
        elif use_bcc == "fcc":
            # Identify b ~ b + (half, half, 0), (half, 0, half), (0, half, half)
            # Canonical: b[0] < half, b[1] < half!
            if b[0] >= half:
                b[0] -= half; b[2] = (b[2] + half) % M
            if b[1] >= half:
                b[1] -= half; b[2] = (b[2] + half) % M
        return tuple(b)

    def compose(f, g):
        fp, fs, fb = f; gp, gs, gb = g
        p = tuple(gp[fp[i]] for i in range(3))
        s = tuple(fs[i] * gs[fp[i]] for i in range(3))
        b = canon_shift([(fs[i] * gb[fp[i]] + fb[i]) % M for i in range(3)])
        return (p, s, b)

    ident = ((0, 1, 2), (1, 1, 1), (0, 0, 0))
    t0 = ((1, 0, 2), (1, 1, 1), (0, 0, 0))
    t1 = ((0, 2, 1), (1, 1, 1), (0, 0, 0))
    t2 = ((0, 1, 2), (1, 1, -1), (0, 0, 0))
    t3 = ((0, 1, 2), (-1, 1, 1), canon_shift([1, 0, 0]))
    gens = [t0, t1, t2, t3]
    seen = {ident: 0}; elems = [ident]; q = [ident]
    while q:
        cur = q.pop(0)
        for g in gens:
            nxt = compose(cur, g)
            if nxt not in seen:
                seen[nxt] = len(elems); elems.append(nxt); q.append(nxt)
    m = len(elems)
    mul = np.zeros((m, m), dtype=np.int32)
    for i, ei in enumerate(elems):
        for j, ej in enumerate(elems):
            mul[i, j] = seen[compose(ei, ej)]
    return m, mul, tuple(seen[g] for g in gens)


if __name__ == "__main__":
    print("=== STAGE 9: 1-BLOCK INTRA-CODE TRANSVERSAL T / CCZ 3D COLOR qLDPC CODES ===")
    for name, M, mode in [
        ("[4,3,4] FCC M=2 (n=96)", 2, "fcc"),
        ("[4,3,4] BCC M=2 (n=192)", 2, "bcc"),
        ("[4,3,4] Cubic M=2 (n=384)", 2, None),
        ("[4,3,4] FCC M=4 (n=768)", 4, "fcc"),
    ]:
        if M == 4:
            continue  # start with <= 384 first!
        t0 = time.time()
        m, mul, t_idx = build_4color_bcc_twisted(M, use_bcc=mode)
        res = build_color_code_3d_from_involutions(mul, t_idx)
        if res is None:
            print(f"  {name}: non-bipartite or degenerate (|G|={m})")
            continue
        k = res["k"]
        print(f"\n[{name}] |G| = {m}, k = {k}, wX = {res['wX']} {res['x_sizes']}, wZ = {res['wZ']} {res['z_sizes']}")
        if k > 0:
            print(f"  1-BLOCK Z_8 stab_ok = {res['stab_ok']} | log_T = {res['log_T']} | 1-BLOCK INTRA-CODE logical CCZ = {res['log_CCZ']}")
            dZ, optZ = exact_css_distance_cpsat(res["H_X"], res["L_X"], time_limit=10.0)
            dX, optX = exact_css_distance_cpsat(res["H_Z"], res["L_Z"], time_limit=10.0)
            print(f"  EXACT DISTANCES: [[{m}, {k}, dZ={dZ}{'' if optZ else '?'}, dX={dX}{'' if optX else '?'}]] ({time.time()-t0:.1f}s)")

    # Extended Track 1-Block Champions (Twisted A_3~ wX=24, wZ=6 & 5-Tet Cubic wX={8,32}, wZ=6):
    import os, sys
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "track_1block"))
    from probe2b_optimal_twisted_a3tilde_involution import build_a3tilde_involution_code
    from probe2_twisted_a3tilde_3d_color import verify_exact_1block_z8
    from probe6_t16_d4_and_5tet_involution import build_5tet_involution_code

    print("\n=== EXTENDED STAGE 9: TWISTED A_3~ (wX=24, wZ=6) & 5-TET (wX={8,32}, wZ=6) 1-BLOCK CHAMPIONS ===")
    for lbl, fn, H in [
        ("A3t_m4_d4 (n=96)", build_a3tilde_involution_code, ((1, 0, 3), (0, 2, 2), (0, 0, 8))),
        ("A3t_m13_d6 (n=312)", build_a3tilde_involution_code, ((1, 0, 23), (0, 1, 39), (0, 0, 52))),
        ("Tet5_m3_d4 (n=120)", build_5tet_involution_code, ((2, 0, 2), (0, 2, 2), (0, 0, 6))),
    ]:
        t0 = time.time()
        H_X, H_Z, sig, info = fn(H)
        k, ok, lT, lCS, lCCZ, _, _, L_X, L_Z = verify_exact_1block_z8(H_X, H_Z, sig)
        dZ, optZ = exact_css_distance_cpsat(H_X, L_X, time_limit=10.0)
        print(f"  [{lbl}] [[{info['n']}, {k}, dZ={dZ}{'' if optZ else '?'}]] wX={info['wX_set']} wZ={info['wZ_set']} | Z8_ok={ok} #CCZ={len(lCCZ)} ({time.time()-t0:.1f}s)")
    print("  (See track_1block/certify_1block_champions.py & track_1block/TRACK_1BLOCK_REPORT.md for all 14 certified champions.)")
