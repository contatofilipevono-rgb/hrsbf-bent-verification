# H(16,4) B0_00 K=1 — Live Closure Ledger & Hard-Core Profiler

- **Updated (UTC):** `2027-01-01T14:38:18Z`
- **Dispatcher Status:** `ACTIVE (24/7)`
- **Soundness Contract:** `cut_mask_hex=4022290055e4975c114151c0550`, `cut_rhs=0`, `extra_lin_eqs=[]`, `use_poisson=0`, `gen101_filter=0`, `total_fine=480`
- **Global Progress:** **`471 / 7680` fine shards CLOSED (`6.13%`)** | **`0 / 16` reps 100% closed**
- **Open Breakdown:** Pending=`7140` | Pass-2 Hard Cores=`49` | Early-Stop=`0` | Super-Hard=`20` | Errors/Alerts=`0`
- **In-Flight Runs:** `1`

## Per-Representative Progress & Difficulty

| Rep | Tipo | Closed / 480 | Pending | Hard (P2) | Early Stop | Super-Hard | Errors | Med / Max wall | Tier |
|---|---|---:|---:|---:|---:|---:|---:|---:|---|
| `e=41` | A (`k1_a`) | **460/480** (95.8%) | 0 | 0 | 0 | 20 | 0 | 1233s / 17049s | **SUPER_HARD** |
| `e=61` | B (`k1_b`) | **11/480** (2.3%) | 420 | 49 | 0 | 0 | 0 | 5401s / 6317s | **HARD** |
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
| `e=61` | `r10` | **17** |
| `e=61` | `r37` | **17** |
| `e=41` | `r4` | **13** |
| `e=61` | `r48` | **8** |
| `e=41` | `r5` | **7** |
| `e=61` | `r47` | **7** |

## Hard-Core Catalog (Top 50 of 69)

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
| `e=61` (`k1_b`) | `10` | `OPEN_HARD` | `r10` | 6317.1 | 1 | `53140999657` | `D0_CHILD_OPEN_r10` |
| `e=61` (`k1_b`) | `323` | `OPEN_HARD` | `r47` | 6127.6 | 1 | `53140999657` | `D0_CHILD_OPEN_r47` |
| `e=61` (`k1_b`) | `171` | `OPEN_HARD` | `r37` | 5699.6 | 1 | `53140999657` | `D0_CHILD_OPEN_r37` |
| `e=61` (`k1_b`) | `326` | `OPEN_HARD` | `r47` | 5663.1 | 1 | `53140999657` | `D0_CHILD_OPEN_r47` |
| `e=61` (`k1_b`) | `19` | `OPEN_HARD` | `r10` | 5495.3 | 1 | `53140999657` | `D0_CHILD_OPEN_r10` |
| `e=61` (`k1_b`) | `9` | `OPEN_HARD` | `r10` | 5489.4 | 1 | `53140999657` | `D0_CHILD_OPEN_r10` |
| `e=61` (`k1_b`) | `11` | `OPEN_HARD` | `r10` | 5489.2 | 1 | `53140999657` | `D0_CHILD_OPEN_r10` |
| `e=61` (`k1_b`) | `166` | `OPEN_HARD` | `r37` | 5487.6 | 1 | `53140999657` | `D0_CHILD_OPEN_r37` |
| `e=61` (`k1_b`) | `179` | `OPEN_HARD` | `r37` | 5481.7 | 1 | `53140999657` | `D0_CHILD_OPEN_r37` |
| `e=61` (`k1_b`) | `177` | `OPEN_HARD` | `r37` | 5478.0 | 1 | `53140999657` | `D0_CHILD_OPEN_r37` |
| `e=61` (`k1_b`) | `331` | `OPEN_HARD` | `r48` | 5477.9 | 1 | `53140999657` | `D0_CHILD_OPEN_r48` |
| `e=61` (`k1_b`) | `168` | `OPEN_HARD` | `r37` | 5459.2 | 1 | `53140999657` | `D0_CHILD_OPEN_r37` |
| `e=61` (`k1_b`) | `335` | `OPEN_HARD` | `r48` | 5456.2 | 1 | `53140999657` | `D0_CHILD_OPEN_r48` |
| `e=61` (`k1_b`) | `15` | `OPEN_HARD` | `r10` | 5445.0 | 1 | `53140999657` | `D0_CHILD_OPEN_r10` |
| `e=61` (`k1_b`) | `325` | `OPEN_HARD` | `r47` | 5442.1 | 1 | `53140999657` | `D0_CHILD_OPEN_r47` |
| `e=61` (`k1_b`) | `6` | `OPEN_HARD` | `r10` | 5436.4 | 1 | `53140999657` | `D0_CHILD_OPEN_r10` |
| `e=61` (`k1_b`) | `12` | `OPEN_HARD` | `r10` | 5421.9 | 1 | `53140999657` | `D0_CHILD_OPEN_r10` |
| `e=61` (`k1_b`) | `175` | `OPEN_HARD` | `r37` | 5416.6 | 1 | `53140999657` | `D0_CHILD_OPEN_r37` |
| `e=61` (`k1_b`) | `167` | `OPEN_HARD` | `r37` | 5416.5 | 1 | `53140999657` | `D0_CHILD_OPEN_r37` |
| `e=61` (`k1_b`) | `5` | `OPEN_HARD` | `r10` | 5414.3 | 1 | `53140999657` | `D0_CHILD_OPEN_r10` |
| `e=61` (`k1_b`) | `337` | `OPEN_HARD` | `r48` | 5410.8 | 1 | `53140999657` | `D0_CHILD_OPEN_r48` |
| `e=61` (`k1_b`) | `164` | `OPEN_HARD` | `r37` | 5410.3 | 1 | `53140999657` | `D0_CHILD_OPEN_r37` |
| `e=61` (`k1_b`) | `173` | `OPEN_HARD` | `r37` | 5409.0 | 1 | `53140999657` | `D0_CHILD_OPEN_r37` |
| `e=61` (`k1_b`) | `13` | `OPEN_HARD` | `r10` | 5408.0 | 1 | `53140999657` | `D0_CHILD_OPEN_r10` |
| `e=61` (`k1_b`) | `330` | `OPEN_HARD` | `r48` | 5406.5 | 1 | `53140999657` | `D0_CHILD_OPEN_r48` |
| `e=61` (`k1_b`) | `8` | `OPEN_HARD` | `r10` | 5406.1 | 1 | `53140999657` | `D0_CHILD_OPEN_r10` |
| `e=61` (`k1_b`) | `163` | `OPEN_HARD` | `r37` | 5405.9 | 1 | `53140999657` | `D0_CHILD_OPEN_r37` |
| `e=61` (`k1_b`) | `333` | `OPEN_HARD` | `r48` | 5402.2 | 1 | `53140999657` | `D0_CHILD_OPEN_r48` |
| `e=61` (`k1_b`) | `324` | `OPEN_HARD` | `r47` | 5402.0 | 1 | `53140999657` | `D0_CHILD_OPEN_r47` |
| `e=61` (`k1_b`) | `17` | `OPEN_HARD` | `r10` | 5401.5 | 1 | `53140999657` | `D0_CHILD_OPEN_r10` |

## Recent Alerts (Last 15)

- `2027-01-01T12:51:17Z` **[WARN]** SUPER_HARD_EARLY_STOP (Pass 2) run=53111206590 e=41 fine=351 wall=2500.3s reason=D0_CHILD_OPEN_r5
- `2026-12-31T19:22:31Z` **[WARN]** EARLY_STOP (Pass 1) run=52986147808 e=41 fine=353 wall=805.7s (<85% of 90m) reason=D0_CHILD_OPEN_r5 — queued for Pass 2 (max_depth=40)
- `2026-12-31T19:22:31Z` **[WARN]** EARLY_STOP (Pass 1) run=52986147808 e=41 fine=351 wall=2419.2s (<85% of 90m) reason=D0_CHILD_OPEN_r5 — queued for Pass 2 (max_depth=40)
- `2026-12-31T19:22:31Z` **[WARN]** EARLY_STOP (Pass 1) run=52986147808 e=41 fine=348 wall=1829.9s (<85% of 90m) reason=D0_CHILD_OPEN_r5 — queued for Pass 2 (max_depth=40)
- `2026-12-31T19:22:31Z` **[WARN]** EARLY_STOP (Pass 1) run=52986147808 e=41 fine=345 wall=3044.9s (<85% of 90m) reason=D0_CHILD_OPEN_r5 — queued for Pass 2 (max_depth=40)
