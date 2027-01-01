# H(16,4) B0_00 K=1 — Live Closure Ledger & Hard-Core Profiler

- **Updated (UTC):** `2027-01-01T23:31:27Z`
- **Dispatcher Status:** `ACTIVE (24/7)`
- **Soundness Contract:** `cut_mask_hex=4022290055e4975c114151c0550`, `cut_rhs=0`, `extra_lin_eqs=[]`, `use_poisson=0`, `gen101_filter=0`, `total_fine=480`
- **Global Progress:** **`533 / 7680` fine shards CLOSED (`6.94%`)** | **`0 / 16` reps 100% closed**
- **Open Breakdown:** Pending=`6900` | Pass-2 Hard Cores=`247` | Early-Stop=`0` | Super-Hard=`0` | Errors/Alerts=`0`
- **In-Flight Runs:** `1`

## Per-Representative Progress & Difficulty

| Rep | Tipo | Closed / 480 | Pending | Hard (P2) | Early Stop | Super-Hard | Errors | Med / Max wall | Tier |
|---|---|---:|---:|---:|---:|---:|---:|---:|---|
| `e=41` | A (`k1_a`) | **460/480** (95.8%) | 0 | 20 | 0 | 0 | 0 | 1233s / 17049s | **MEDIUM** |
| `e=61` | B (`k1_b`) | **73/480** (15.2%) | 180 | 227 | 0 | 0 | 0 | 5398s / 7320s | **HARD** |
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
| `e=61` | `r19` | **25** |
| `e=61` | `r48` | **24** |
| `e=61` | `r50` | **24** |
| `e=61` | `r10` | **23** |
| `e=61` | `r39` | **23** |
| `e=61` | `r17` | **20** |
| `e=61` | `r38` | **20** |
| `e=61` | `r58` | **19** |
| `e=61` | `r37` | **17** |
| `e=61` | `r43` | **16** |
| `e=41` | `r4` | **13** |
| `e=61` | `r27` | **9** |
| `e=41` | `r5` | **7** |
| `e=61` | `r47` | **7** |

## Hard-Core Catalog (Top 50 of 247)

| Rep | Fine / 480 | Status | D0 Root | Wall (s) | Attempts | Last Run | Reason |
|---|---:|---|---|---:|---:|---:|---|
| `e=41` (`k1_a`) | `221` | `OPEN_HARD` | `r4` | 17049.0 | 2 | `53081876414` | `D0_CHILD_OPEN_r4` |
| `e=41` (`k1_a`) | `229` | `OPEN_HARD` | `r4` | 16965.2 | 2 | `53081876414` | `D0_CHILD_OPEN_r4` |
| `e=41` (`k1_a`) | `223` | `OPEN_HARD` | `r4` | 16954.8 | 2 | `53081876414` | `D0_CHILD_OPEN_r4` |
| `e=41` (`k1_a`) | `225` | `OPEN_HARD` | `r4` | 16905.5 | 2 | `53081876414` | `D0_CHILD_OPEN_r4` |
| `e=41` (`k1_a`) | `220` | `OPEN_HARD` | `r4` | 16892.4 | 2 | `53081876414` | `D0_CHILD_OPEN_r4` |
| `e=41` (`k1_a`) | `184` | `OPEN_HARD` | `r4` | 16819.8 | 2 | `53081876414` | `D0_CHILD_OPEN_r4` |
| `e=41` (`k1_a`) | `181` | `OPEN_HARD` | `r4` | 16818.0 | 2 | `53081876414` | `D0_CHILD_OPEN_r4` |
| `e=41` (`k1_a`) | `185` | `OPEN_HARD` | `r4` | 16809.9 | 2 | `53081876414` | `D0_CHILD_OPEN_r4` |
| `e=41` (`k1_a`) | `182` | `OPEN_HARD` | `r4` | 16807.5 | 2 | `53081876414` | `D0_CHILD_OPEN_r4` |
| `e=41` (`k1_a`) | `273` | `OPEN_HARD` | `r5` | 16800.9 | 2 | `53111206590` | `D0_CHILD_OPEN_r5` |
| `e=41` (`k1_a`) | `183` | `OPEN_HARD` | `r4` | 16800.0 | 2 | `53081876414` | `D0_CHILD_OPEN_r4` |
| `e=41` (`k1_a`) | `293` | `OPEN_HARD` | `r5` | 16797.9 | 2 | `53111206590` | `D0_CHILD_OPEN_r5` |
| `e=41` (`k1_a`) | `348` | `OPEN_HARD` | `r5` | 16796.8 | 2 | `53111206590` | `D0_CHILD_OPEN_r5` |
| `e=41` (`k1_a`) | `180` | `OPEN_HARD` | `r4` | 16795.8 | 2 | `53081876414` | `D0_CHILD_OPEN_r4` |
| `e=41` (`k1_a`) | `270` | `OPEN_HARD` | `r5` | 16795.6 | 2 | `53111206590` | `D0_CHILD_OPEN_r5` |
| `e=41` (`k1_a`) | `353` | `OPEN_HARD` | `r5` | 16793.8 | 2 | `53111206590` | `D0_CHILD_OPEN_r5` |
| `e=41` (`k1_a`) | `222` | `OPEN_HARD` | `r4` | 16793.5 | 2 | `53081876414` | `D0_CHILD_OPEN_r4` |
| `e=41` (`k1_a`) | `345` | `OPEN_HARD` | `r5` | 16793.5 | 2 | `53111206590` | `D0_CHILD_OPEN_r5` |
| `e=41` (`k1_a`) | `224` | `OPEN_HARD` | `r4` | 16790.3 | 2 | `53081876414` | `D0_CHILD_OPEN_r4` |
| `e=61` (`k1_b`) | `40` | `OPEN_HARD` | `r17` | 7319.9 | 1 | `53164254875` | `D0_CHILD_OPEN_r17` |
| `e=61` (`k1_b`) | `401` | `OPEN_HARD` | `r58` | 7067.7 | 1 | `53202809041` | `D0_CHILD_OPEN_r58` |
| `e=61` (`k1_b`) | `400` | `OPEN_HARD` | `r58` | 6904.5 | 1 | `53202809041` | `D0_CHILD_OPEN_r58` |
| `e=61` (`k1_b`) | `80` | `OPEN_HARD` | `r19` | 6799.6 | 1 | `53202809041` | `D0_CHILD_OPEN_r19` |
| `e=61` (`k1_b`) | `89` | `OPEN_HARD` | `r19` | 6432.5 | 1 | `53202809041` | `D0_CHILD_OPEN_r19` |
| `e=61` (`k1_b`) | `10` | `OPEN_HARD` | `r10` | 6317.1 | 1 | `53140999657` | `D0_CHILD_OPEN_r10` |
| `e=61` (`k1_b`) | `323` | `OPEN_HARD` | `r47` | 6127.6 | 1 | `53140999657` | `D0_CHILD_OPEN_r47` |
| `e=61` (`k1_b`) | `386` | `OPEN_HARD` | `r50` | 5968.2 | 1 | `53190651891` | `D0_CHILD_OPEN_r50` |
| `e=61` (`k1_b`) | `247` | `OPEN_HARD` | `r43` | 5913.2 | 1 | `53202809041` | `D0_CHILD_OPEN_r43` |
| `e=61` (`k1_b`) | `399` | `OPEN_HARD` | `r58` | 5886.8 | 1 | `53190651891` | `D0_CHILD_OPEN_r58` |
| `e=61` (`k1_b`) | `372` | `OPEN_HARD` | `r50` | 5724.4 | 1 | `53164254875` | `D0_CHILD_OPEN_r50` |
| `e=61` (`k1_b`) | `171` | `OPEN_HARD` | `r37` | 5699.6 | 1 | `53140999657` | `D0_CHILD_OPEN_r37` |
| `e=61` (`k1_b`) | `360` | `OPEN_HARD` | `r50` | 5683.6 | 1 | `53164254875` | `D0_CHILD_OPEN_r50` |
| `e=61` (`k1_b`) | `344` | `OPEN_HARD` | `r48` | 5668.0 | 1 | `53153012228` | `D0_CHILD_OPEN_r48` |
| `e=61` (`k1_b`) | `384` | `OPEN_HARD` | `r50` | 5664.9 | 1 | `53190651891` | `D0_CHILD_OPEN_r50` |
| `e=61` (`k1_b`) | `326` | `OPEN_HARD` | `r47` | 5663.1 | 1 | `53140999657` | `D0_CHILD_OPEN_r47` |
| `e=61` (`k1_b`) | `361` | `OPEN_HARD` | `r50` | 5645.1 | 1 | `53164254875` | `D0_CHILD_OPEN_r50` |
| `e=61` (`k1_b`) | `418` | `OPEN_HARD` | `r58` | 5644.4 | 1 | `53202809041` | `D0_CHILD_OPEN_r58` |
| `e=61` (`k1_b`) | `371` | `OPEN_HARD` | `r50` | 5614.5 | 1 | `53164254875` | `D0_CHILD_OPEN_r50` |
| `e=61` (`k1_b`) | `244` | `OPEN_HARD` | `r43` | 5596.1 | 1 | `53202809041` | `D0_CHILD_OPEN_r43` |
| `e=61` (`k1_b`) | `357` | `OPEN_HARD` | `r48` | 5587.3 | 1 | `53153012228` | `D0_CHILD_OPEN_r48` |
| `e=61` (`k1_b`) | `211` | `OPEN_HARD` | `r39` | 5577.4 | 1 | `53164254875` | `D0_CHILD_OPEN_r39` |
| `e=61` (`k1_b`) | `61` | `OPEN_HARD` | `r19` | 5571.7 | 1 | `53190651891` | `D0_CHILD_OPEN_r19` |
| `e=61` (`k1_b`) | `368` | `OPEN_HARD` | `r50` | 5563.6 | 1 | `53164254875` | `D0_CHILD_OPEN_r50` |
| `e=61` (`k1_b`) | `35` | `OPEN_HARD` | `r17` | 5550.3 | 1 | `53153012228` | `D0_CHILD_OPEN_r17` |
| `e=61` (`k1_b`) | `375` | `OPEN_HARD` | `r50` | 5537.1 | 1 | `53164254875` | `D0_CHILD_OPEN_r50` |
| `e=61` (`k1_b`) | `189` | `OPEN_HARD` | `r38` | 5530.9 | 1 | `53153012228` | `D0_CHILD_OPEN_r38` |
| `e=61` (`k1_b`) | `78` | `OPEN_HARD` | `r19` | 5524.1 | 1 | `53190651891` | `D0_CHILD_OPEN_r19` |
| `e=61` (`k1_b`) | `51` | `OPEN_HARD` | `r17` | 5523.2 | 1 | `53164254875` | `D0_CHILD_OPEN_r17` |
| `e=61` (`k1_b`) | `374` | `OPEN_HARD` | `r50` | 5511.6 | 1 | `53164254875` | `D0_CHILD_OPEN_r50` |
| `e=61` (`k1_b`) | `412` | `OPEN_HARD` | `r58` | 5504.5 | 1 | `53202809041` | `D0_CHILD_OPEN_r58` |

## Recent Alerts (Last 15)

- `2027-01-01T22:09:23Z` **[INFO]** Re-queued SUPER_HARD shards to OPEN_HARD for upgraded solver (commit 019cd89): {'41': 20, '61': 2}
- `2027-01-01T12:51:17Z` **[WARN]** SUPER_HARD_EARLY_STOP (Pass 2) run=53111206590 e=41 fine=351 wall=2500.3s reason=D0_CHILD_OPEN_r5
- `2026-12-31T19:22:31Z` **[WARN]** EARLY_STOP (Pass 1) run=52986147808 e=41 fine=353 wall=805.7s (<85% of 90m) reason=D0_CHILD_OPEN_r5 — queued for Pass 2 (max_depth=40)
- `2026-12-31T19:22:31Z` **[WARN]** EARLY_STOP (Pass 1) run=52986147808 e=41 fine=351 wall=2419.2s (<85% of 90m) reason=D0_CHILD_OPEN_r5 — queued for Pass 2 (max_depth=40)
- `2026-12-31T19:22:31Z` **[WARN]** EARLY_STOP (Pass 1) run=52986147808 e=41 fine=348 wall=1829.9s (<85% of 90m) reason=D0_CHILD_OPEN_r5 — queued for Pass 2 (max_depth=40)
- `2026-12-31T19:22:31Z` **[WARN]** EARLY_STOP (Pass 1) run=52986147808 e=41 fine=345 wall=3044.9s (<85% of 90m) reason=D0_CHILD_OPEN_r5 — queued for Pass 2 (max_depth=40)
