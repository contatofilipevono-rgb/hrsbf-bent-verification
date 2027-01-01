# H(16,4) B0_00 K=1 — Live Closure Ledger & Hard-Core Profiler

- **Updated (UTC):** `2027-01-01T12:51:17Z`
- **Dispatcher Status:** `ACTIVE (24/7)`
- **Soundness Contract:** `cut_mask_hex=4022290055e4975c114151c0550`, `cut_rhs=0`, `extra_lin_eqs=[]`, `use_poisson=0`, `gen101_filter=0`, `total_fine=480`
- **Global Progress:** **`460 / 7680` fine shards CLOSED (`5.99%`)** | **`0 / 16` reps 100% closed**
- **Open Breakdown:** Pending=`7200` | Pass-2 Hard Cores=`0` | Early-Stop=`0` | Super-Hard=`20` | Errors/Alerts=`0`
- **In-Flight Runs:** `1`

## Per-Representative Progress & Difficulty

| Rep | Tipo | Closed / 480 | Pending | Hard (P2) | Early Stop | Super-Hard | Errors | Med / Max wall | Tier |
|---|---|---:|---:|---:|---:|---:|---:|---:|---|
| `e=41` | A (`k1_a`) | **460/480** (95.8%) | 0 | 0 | 0 | 20 | 0 | 1233s / 17049s | **SUPER_HARD** |
| `e=61` | B (`k1_b`) | **0/480** (0.0%) | 480 | 0 | 0 | 0 | 0 | - / - | **QUEUED** |
| `e=9` | A (`k1_a`) | **0/480** (0.0%) | 480 | 0 | 0 | 0 | 0 | - / - | **QUEUED** |
| `e=35` | B (`k1_b`) | **0/480** (0.0%) | 480 | 0 | 0 | 0 | 0 | - / - | **QUEUED** |
| `e=63` | B (`k1_b`) | **0/480** (0.0%) | 480 | 0 | 0 | 0 | 0 | - / - | **QUEUED** |
| `e=33` | A (`k1_a`) | **0/480** (0.0%) | 480 | 0 | 0 | 0 | 0 | - / - | **QUEUED** |
| `e=21` | B (`k1_b`) | **0/480** (0.0%) | 480 | 0 | 0 | 0 | 0 | - / - | **QUEUED** |
| `e=1` | A (`k1_a`) | **0/480** (0.0%) | 480 | 0 | 0 | 0 | 0 | - / - | **QUEUED** |
| `e=11` | A (`k1_a`) | **0/480** (0.0%) | 480 | 0 | 0 | 0 | 0 | - / - | **QUEUED** |
| `e=23` | A (`k1_a`) | **0/480** (0.0%) | 480 | 0 | 0 | 0 | 0 | - / - | **QUEUED** |
| `e=43` | A (`k1_a`) | **0/480** (0.0%) | 480 | 0 | 0 | 0 | 0 | - / - | **QUEUED** |
| `e=55` | A (`k1_a`) | **0/480** (0.0%) | 480 | 0 | 0 | 0 | 0 | - / - | **QUEUED** |
| `e=3` | B (`k1_b`) | **0/480** (0.0%) | 480 | 0 | 0 | 0 | 0 | - / - | **QUEUED** |
| `e=29` | B (`k1_b`) | **0/480** (0.0%) | 480 | 0 | 0 | 0 | 0 | - / - | **QUEUED** |
| `e=31` | B (`k1_b`) | **0/480** (0.0%) | 480 | 0 | 0 | 0 | 0 | - / - | **QUEUED** |
| `e=53` | B (`k1_b`) | **0/480** (0.0%) | 480 | 0 | 0 | 0 | 0 | - / - | **QUEUED** |

## D0 Root Hotspot Map (Where Hard Cores Cluster)

| Rep | D0 Root | Open Hard/Early/Super Fine Shards |
|---|---|---:|
| `e=41` | `r4` | **13** |
| `e=41` | `r5` | **7** |

## Hard-Core Catalog (Top 20 of 20)

| Rep | Fine / 480 | Status | D0 Root | Wall (s) | Attempts | Last Run | Reason |
|---|---:|---|---|---:|---:|---:|---|
| `e=41` (`k1_a`) | `351` | `SUPER_HARD_EARLY_STOP` | `r5` | 2500.3 | 2 | `53111206590` | `D0_CHILD_OPEN_r5` |
| `e=41` (`k1_a`) | `221` | `SUPER_HARD` | `r4` | 17049.0 | 2 | `53081876414` | `D0_CHILD_OPEN_r4` |
| `e=41` (`k1_a`) | `229` | `SUPER_HARD` | `r4` | 16965.2 | 2 | `53081876414` | `D0_CHILD_OPEN_r4` |
| `e=41` (`k1_a`) | `223` | `SUPER_HARD` | `r4` | 16954.8 | 2 | `53081876414` | `D0_CHILD_OPEN_r4` |
| `e=41` (`k1_a`) | `225` | `SUPER_HARD` | `r4` | 16905.5 | 2 | `53081876414` | `D0_CHILD_OPEN_r4` |
| `e=41` (`k1_a`) | `220` | `SUPER_HARD` | `r4` | 16892.4 | 2 | `53081876414` | `D0_CHILD_OPEN_r4` |
| `e=41` (`k1_a`) | `184` | `SUPER_HARD` | `r4` | 16819.8 | 2 | `53081876414` | `D0_CHILD_OPEN_r4` |
| `e=41` (`k1_a`) | `181` | `SUPER_HARD` | `r4` | 16818.0 | 2 | `53081876414` | `D0_CHILD_OPEN_r4` |
| `e=41` (`k1_a`) | `185` | `SUPER_HARD` | `r4` | 16809.9 | 2 | `53081876414` | `D0_CHILD_OPEN_r4` |
| `e=41` (`k1_a`) | `182` | `SUPER_HARD` | `r4` | 16807.5 | 2 | `53081876414` | `D0_CHILD_OPEN_r4` |
| `e=41` (`k1_a`) | `273` | `SUPER_HARD` | `r5` | 16800.9 | 2 | `53111206590` | `D0_CHILD_OPEN_r5` |
| `e=41` (`k1_a`) | `183` | `SUPER_HARD` | `r4` | 16800.0 | 2 | `53081876414` | `D0_CHILD_OPEN_r4` |
| `e=41` (`k1_a`) | `293` | `SUPER_HARD` | `r5` | 16797.9 | 2 | `53111206590` | `D0_CHILD_OPEN_r5` |
| `e=41` (`k1_a`) | `348` | `SUPER_HARD` | `r5` | 16796.8 | 2 | `53111206590` | `D0_CHILD_OPEN_r5` |
| `e=41` (`k1_a`) | `180` | `SUPER_HARD` | `r4` | 16795.8 | 2 | `53081876414` | `D0_CHILD_OPEN_r4` |
| `e=41` (`k1_a`) | `270` | `SUPER_HARD` | `r5` | 16795.6 | 2 | `53111206590` | `D0_CHILD_OPEN_r5` |
| `e=41` (`k1_a`) | `353` | `SUPER_HARD` | `r5` | 16793.8 | 2 | `53111206590` | `D0_CHILD_OPEN_r5` |
| `e=41` (`k1_a`) | `222` | `SUPER_HARD` | `r4` | 16793.5 | 2 | `53081876414` | `D0_CHILD_OPEN_r4` |
| `e=41` (`k1_a`) | `345` | `SUPER_HARD` | `r5` | 16793.5 | 2 | `53111206590` | `D0_CHILD_OPEN_r5` |
| `e=41` (`k1_a`) | `224` | `SUPER_HARD` | `r4` | 16790.3 | 2 | `53081876414` | `D0_CHILD_OPEN_r4` |

## Recent Alerts (Last 15)

- `2027-01-01T12:51:17Z` **[WARN]** SUPER_HARD_EARLY_STOP (Pass 2) run=53111206590 e=41 fine=351 wall=2500.3s reason=D0_CHILD_OPEN_r5
- `2026-12-31T19:22:31Z` **[WARN]** EARLY_STOP (Pass 1) run=52986147808 e=41 fine=353 wall=805.7s (<85% of 90m) reason=D0_CHILD_OPEN_r5 — queued for Pass 2 (max_depth=40)
- `2026-12-31T19:22:31Z` **[WARN]** EARLY_STOP (Pass 1) run=52986147808 e=41 fine=351 wall=2419.2s (<85% of 90m) reason=D0_CHILD_OPEN_r5 — queued for Pass 2 (max_depth=40)
- `2026-12-31T19:22:31Z` **[WARN]** EARLY_STOP (Pass 1) run=52986147808 e=41 fine=348 wall=1829.9s (<85% of 90m) reason=D0_CHILD_OPEN_r5 — queued for Pass 2 (max_depth=40)
- `2026-12-31T19:22:31Z` **[WARN]** EARLY_STOP (Pass 1) run=52986147808 e=41 fine=345 wall=3044.9s (<85% of 90m) reason=D0_CHILD_OPEN_r5 — queued for Pass 2 (max_depth=40)
