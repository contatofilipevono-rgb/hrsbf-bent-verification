# H(16,4) B0_00 K=1 — Live Closure Ledger & Hard-Core Profiler

- **Updated (UTC):** `2027-01-01T02:31:33Z`
- **Dispatcher Status:** `ACTIVE (24/7)`
- **Soundness Contract:** `cut_mask_hex=4022290055e4975c114151c0550`, `cut_rhs=0`, `extra_lin_eqs=[]`, `use_poisson=0`, `gen101_filter=0`, `total_fine=480`
- **Global Progress:** **`393 / 7680` fine shards CLOSED (`5.12%`)** | **`0 / 16` reps 100% closed**
- **Open Breakdown:** Pending=`7260` | Pass-2 Hard Cores=`23` | Early-Stop=`4` | Super-Hard=`0` | Errors/Alerts=`0`
- **In-Flight Runs:** `1`

## Per-Representative Progress & Difficulty

| Rep | Tipo | Closed / 480 | Pending | Hard (P2) | Early Stop | Super-Hard | Errors | Med / Max wall | Tier |
|---|---|---:|---:|---:|---:|---:|---:|---:|---|
| `e=41` | A (`k1_a`) | **393/480** (81.9%) | 60 | 23 | 4 | 0 | 0 | 1252s / 5806s | **MEDIUM** |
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
| `e=41` | `r4` | **20** |
| `e=41` | `r5` | **7** |

## Hard-Core Catalog (Top 27 of 27)

| Rep | Fine / 480 | Status | D0 Root | Wall (s) | Attempts | Last Run | Reason |
|---|---:|---|---|---:|---:|---:|---|
| `e=41` (`k1_a`) | `345` | `EARLY_STOP` | `r5` | 3044.9 | 1 | `52986147808` | `D0_CHILD_OPEN_r5` |
| `e=41` (`k1_a`) | `351` | `EARLY_STOP` | `r5` | 2419.2 | 1 | `52986147808` | `D0_CHILD_OPEN_r5` |
| `e=41` (`k1_a`) | `348` | `EARLY_STOP` | `r5` | 1829.9 | 1 | `52986147808` | `D0_CHILD_OPEN_r5` |
| `e=41` (`k1_a`) | `353` | `EARLY_STOP` | `r5` | 805.7 | 1 | `52986147808` | `D0_CHILD_OPEN_r5` |
| `e=41` (`k1_a`) | `181` | `OPEN_HARD` | `r4` | 5806.4 | 1 | `52986147808` | `D0_CHILD_OPEN_r4` |
| `e=41` (`k1_a`) | `227` | `OPEN_HARD` | `r4` | 5570.9 | 1 | `53013943188` | `D0_CHILD_OPEN_r4` |
| `e=41` (`k1_a`) | `270` | `OPEN_HARD` | `r5` | 5563.1 | 1 | `53055218363` | `D0_CHILD_OPEN_r5` |
| `e=41` (`k1_a`) | `222` | `OPEN_HARD` | `r4` | 5533.7 | 1 | `53013943188` | `D0_CHILD_OPEN_r4` |
| `e=41` (`k1_a`) | `188` | `OPEN_HARD` | `r4` | 5531.6 | 1 | `52986147808` | `D0_CHILD_OPEN_r4` |
| `e=41` (`k1_a`) | `221` | `OPEN_HARD` | `r4` | 5478.6 | 1 | `53013943188` | `D0_CHILD_OPEN_r4` |
| `e=41` (`k1_a`) | `229` | `OPEN_HARD` | `r4` | 5464.8 | 1 | `53013943188` | `D0_CHILD_OPEN_r4` |
| `e=41` (`k1_a`) | `223` | `OPEN_HARD` | `r4` | 5464.4 | 1 | `53013943188` | `D0_CHILD_OPEN_r4` |
| `e=41` (`k1_a`) | `187` | `OPEN_HARD` | `r4` | 5441.8 | 1 | `52986147808` | `D0_CHILD_OPEN_r4` |
| `e=41` (`k1_a`) | `183` | `OPEN_HARD` | `r4` | 5434.9 | 1 | `52986147808` | `D0_CHILD_OPEN_r4` |
| `e=41` (`k1_a`) | `228` | `OPEN_HARD` | `r4` | 5413.2 | 1 | `53013943188` | `D0_CHILD_OPEN_r4` |
| `e=41` (`k1_a`) | `184` | `OPEN_HARD` | `r4` | 5406.7 | 1 | `52986147808` | `D0_CHILD_OPEN_r4` |
| `e=41` (`k1_a`) | `186` | `OPEN_HARD` | `r4` | 5405.2 | 1 | `52986147808` | `D0_CHILD_OPEN_r4` |
| `e=41` (`k1_a`) | `180` | `OPEN_HARD` | `r4` | 5404.2 | 1 | `52986147808` | `D0_CHILD_OPEN_r4` |
| `e=41` (`k1_a`) | `293` | `OPEN_HARD` | `r5` | 5399.8 | 1 | `53065975946` | `D0_CHILD_OPEN_r5` |
| `e=41` (`k1_a`) | `224` | `OPEN_HARD` | `r4` | 5398.6 | 1 | `53013943188` | `D0_CHILD_OPEN_r4` |
| `e=41` (`k1_a`) | `182` | `OPEN_HARD` | `r4` | 5397.3 | 1 | `52986147808` | `D0_CHILD_OPEN_r4` |
| `e=41` (`k1_a`) | `225` | `OPEN_HARD` | `r4` | 5396.9 | 1 | `53013943188` | `D0_CHILD_OPEN_r4` |
| `e=41` (`k1_a`) | `273` | `OPEN_HARD` | `r5` | 5394.6 | 1 | `53055218363` | `D0_CHILD_OPEN_r5` |
| `e=41` (`k1_a`) | `185` | `OPEN_HARD` | `r4` | 5394.5 | 1 | `52986147808` | `D0_CHILD_OPEN_r4` |
| `e=41` (`k1_a`) | `226` | `OPEN_HARD` | `r4` | 5392.1 | 1 | `53013943188` | `D0_CHILD_OPEN_r4` |
| `e=41` (`k1_a`) | `220` | `OPEN_HARD` | `r4` | 5391.6 | 1 | `53013943188` | `D0_CHILD_OPEN_r4` |
| `e=41` (`k1_a`) | `189` | `OPEN_HARD` | `r4` | 5387.3 | 1 | `52986147808` | `D0_CHILD_OPEN_r4` |

## Recent Alerts (Last 15)

- `2026-12-31T19:22:31Z` **[WARN]** EARLY_STOP (Pass 1) run=52986147808 e=41 fine=353 wall=805.7s (<85% of 90m) reason=D0_CHILD_OPEN_r5 — queued for Pass 2 (max_depth=40)
- `2026-12-31T19:22:31Z` **[WARN]** EARLY_STOP (Pass 1) run=52986147808 e=41 fine=351 wall=2419.2s (<85% of 90m) reason=D0_CHILD_OPEN_r5 — queued for Pass 2 (max_depth=40)
- `2026-12-31T19:22:31Z` **[WARN]** EARLY_STOP (Pass 1) run=52986147808 e=41 fine=348 wall=1829.9s (<85% of 90m) reason=D0_CHILD_OPEN_r5 — queued for Pass 2 (max_depth=40)
- `2026-12-31T19:22:31Z` **[WARN]** EARLY_STOP (Pass 1) run=52986147808 e=41 fine=345 wall=3044.9s (<85% of 90m) reason=D0_CHILD_OPEN_r5 — queued for Pass 2 (max_depth=40)
