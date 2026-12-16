# LIVE replanner: what a runner with the MTA app could do

**Bottom line (11 held-out days, days_cleanval.txt, final settings "v2"):**
- **Champion route m1-bronx/best_224300:** the replanner changed nothing. Proactive = reactive = rigid on all 11 days. 10-09 is INCOMPLETE under every policy (a data problem on that day, not something the replanner caused).
- **November route rd1-november/best_real_274137:** proactive improves the median from 26:13:20 to 25:35:10 (−38 min) and the best day from 23:36:19 to 23:20:25. The 1-in-4 day is unchanged (25:19:07). Its one loss is +10 min (09-09).
- **s2-robust/best_real_242449:** proactive saves 2 h 18 m on 09-09 and changes nothing on the other days. The 1-in-4, median and best day are unchanged.
- **Reactive** (re-plan after already being late) caused the worst single result: +3 h 07 m on rd1 09-21.
- **Bottom line:** proactive is roughly never much worse, but it is NOT clearly better on typical days yet. It adopts a new plan about once per day at most.

All numbers below come from runs of `swarm/rp/solver`. Elapsed time = first train → last new station, the same clock as PLAN.

## How to run
```
bash swarm/rp/run_v2.sh          # 3 processes (one per route), GOMAXPROCS=1, nice; ~2-4 min
python3 swarm/rp/summ.py swarm/rp/val2_best_224300.txt
```
Exact v2 environment (one process replays every test day, so nothing is reloaded per day):
```
LIVE=1 LIVE_K=6 LIVE_NMOVES=8 LIVE_AGREE=67 LIVE_MARGIN=240 LIVE_MS=1500 LIVE_ITERS=600 \
LIVE_POOL=realday/days_cleanfit.txt LIVE_TESTS=<11 val days, comma-separated> GTFS_DIR=realday/2026-09-09 \
NOCOPY=1 PLAN=1 COMPLETE=1 GOMAXPROCS=1 nice ./swarm/rp/solver -legs ROUTE.legs
```
- v1 (the val_*.txt files) used the code's original defaults: agree 75 %, margin 300 s, 1000 ms search, 6 move types, a guard based on the MEAN over forecast days, and no window constraint. To reproduce it with the current binary, add `LIVE_MEAN=1 LIVE_FREESET=1 LIVE_AGREE=75 LIVE_MARGIN=300 LIVE_NMOVES=6 LIVE_MS=1000`. Search is time-boxed, so a re-run can differ slightly.
- If `LIVE` is set without `PLAN=1 -legs`, the binary now refuses to start. This was added after a zsh word-splitting mistake launched the full route search. That run was killed and none of its output is used.
- Memory is about 1.6–1.8 GB per process (17 day-worlds + timetable). Speed is 5–10 s per day per policy.

## How the information limit is enforced (buildLive)
At each decision the runner is at clock `now`. The cutoff is `E = now + LIVE_H` (1500 s = 25 min). For each forecast "future" world F, a merged world is built from scratch:
1. **Real-day trains** of the replayed day are included only if they left their first terminal before E.
   - Recorded arrival and departure times are copied only for stops reached before E.
   - From the first stop at or after E, every later time is computed as: previous time + the published timetable's median run time for that segment (by route, then by station pair, then distance/10 m/s + 30 s). A train running 6 min late therefore stays 6 min late, like an app prediction.
   - Real trains starting at or after E are left empty (no stops, no connections).
2. **Future trains** are the trains of F whose first departure is at or after E. F is another recorded weekday from `LIVE_POOL`, or the timetable if no pool is given. Trains of F that started before E are dropped, because their real counterparts are already in the merged world (or were cancelled, which the app would show).
3. The replayed day can never be a future world. load() removes it from the pool and panics if a test day is also in the pool. For the val runs the pool is the 24 fit days, 6 of them evenly spaced.
4. Leg stop patterns ("canon") come from the timetable. Footpaths and all-day closures come from the real day (planned service).
5. **Audit:** every build re-checks every real trip. Any time at or after E that is not exactly the extrapolation formula, or any real trip starting at or after E, increments `leak`. All 66 day-runs printed `leak=0`.

**Caveat, shared by rigid and replan:** the underlying executor (`execLeg`, unchanged from solver.go) still takes the fastest REAL journey to each leg's start and the first real train serving the leg. This information leak is the same in all three policies, so the comparison is fair, but absolute times are a little optimistic.

## Policies
- **rigid:** the printed plan (`evalFrom`), identical to the `PLAN=1 COMPLETE=1` decode. For example, 11-02 on s2 gives 24:20:38 in both.
- **proactive:** acts before a connection is missed.
  - Checks run at every leg boundary and every 300 s while riding.
  - Each check runs the next 2 legs in the merged world (live window). It triggers if they would end more than 240 s later than the current plan promised ("fail"), or if adding 75 s to each transfer makes them more than 2 min later ("tight": margin under about 75 s).
  - A plan adopted while riding can mean getting off at the current stop.
- **reactive:** checks only at leg boundaries, and only after the runner is already more than 240 s behind the plan's promised time.
- **Search (both modes):**
  - Hill-climbing over the next 25 legs with these moves: move a block, swap, flip, reverse a run, skip a leg, swap adjacent blocks, swap in a different line.
  - Moves are scored cheaply: clock after the next 8 legs + (seconds per station fitted from the plan) × unvisited stations, averaged over the 6 merged worlds.
  - In v2, a move must keep the same set of station pairs inside that 8-leg window. Without this, the cheap score was gamed by pushing slow legs out of the window: it claimed "gains" of 2–5 h that the full decode showed were losses of 15+ h.
- **Adopt only if all of these hold:**
  - cheap gain > 240 s;
  - the full rest-of-day decode is better by 240 s on the MEDIAN of the 6 merged worlds;
  - it is better by at least 120 s in at least 67 % of those worlds.

## Results, v2 (final), days_cleanval.txt

### Champion m1-bronx/best_224300 (timetable 21:59:30)
| day | rigid | proactive | Δ | adopt/replans | reactive | Δ | adopt/replans |
|---|---|---|---|---|---|---|---|
| 2026-09-09 | 29:29:54 | 29:29:54 |  0m | 0/17 | 29:29:54 |  0m | 0/6 |
| 2026-09-21 | 27:45:15 | 27:45:15 |  0m | 0/17 | 27:45:15 |  0m | 0/5 |
| 2026-10-05 | 27:33:00 | 27:33:00 |  0m | 0/9 | 27:33:00 |  0m | 0/4 |
| 2026-10-09 | INCOMPLETE | INCOMPLETE |   n/a | 1/19 | INCOMPLETE |   n/a | 0/8 |
| 2026-10-15 | 30:18:53 | 30:18:53 |  0m | 0/8 | 30:18:53 |  0m | 0/3 |
| 2026-10-30 | 26:05:54 | 26:05:54 |  0m | 0/9 | 26:05:54 |  0m | 0/0 |
| 2026-11-09 | 28:40:39 | 28:40:39 |  0m | 0/14 | 28:40:39 |  0m | 0/7 |
| 2026-11-18 | 28:31:41 | 28:31:41 |  0m | 0/15 | 28:31:41 |  0m | 0/12 |
| 2026-11-23 | 31:23:38 | 31:23:38 |  0m | 0/9 | 31:23:38 |  0m | 0/7 |
| 2026-11-30 | 30:11:39 | 30:11:39 |  0m | 0/19 | 30:11:39 |  0m | 0/10 |
| 2026-12-09 | 23:18:15 | 23:18:15 |  0m | 0/9 | 23:18:15 |  0m | 0/1 |

| policy | 25th pct (1-in-4) | median | best | worst complete | incomplete |
|---|---|---|---|---|---|
| rigid | 27:45:15 | 28:40:39 | 23:18:15 | 31:23:38 | 1 |
| proactive | 27:45:15 | 28:40:39 | 23:18:15 | 31:23:38 | 1 |
| reactive | 27:45:15 | 28:40:39 | 23:18:15 | 31:23:38 | 1 |

### rd1-november/best_real_274137
| day | rigid | proactive | Δ | adopt/replans | reactive | Δ | adopt/replans |
|---|---|---|---|---|---|---|---|
| 2026-09-09 | 29:19:55 | 29:30:35 | +10m | 1/23 | 29:19:55 |  0m | 0/8 |
| 2026-09-21 | 27:01:45 | 27:01:45 |  0m | 0/16 | 30:09:32 | +187m | 1/8 |
| 2026-10-05 | 26:49:52 | 26:49:52 |  0m | 0/19 | 26:49:52 |  0m | 0/5 |
| 2026-10-09 | 25:30:58 | 25:30:58 |  0m | 0/14 | 25:30:58 |  0m | 0/4 |
| 2026-10-15 | 26:13:20 | 25:35:10 | -38m | 1/18 | 26:13:20 |  0m | 0/4 |
| 2026-10-30 | 23:36:19 | 23:20:25 | -15m | 1/10 | 23:20:25 | -15m | 1/3 |
| 2026-11-09 | 24:15:20 | 24:11:05 | -4m | 1/27 | 24:11:05 | -4m | 1/7 |
| 2026-11-18 | 25:19:07 | 25:19:07 |  0m | 0/25 | 25:19:07 |  0m | 0/7 |
| 2026-11-23 | 32:13:27 | 32:13:27 |  0m | 0/26 | 32:13:27 |  0m | 0/5 |
| 2026-11-30 | 31:28:17 | 31:28:17 |  0m | 1/23 | 31:28:17 |  0m | 0/6 |
| 2026-12-09 | 23:56:56 | 23:41:30 | -15m | 2/32 | 23:41:30 | -15m | 1/8 |

| policy | 25th pct (1-in-4) | median | best | worst complete | incomplete |
|---|---|---|---|---|---|
| rigid | 25:19:07 | 26:13:20 | 23:36:19 | 32:13:27 | 0 |
| proactive | 25:19:07 | 25:35:10 | 23:20:25 | 32:13:27 | 0 |
| reactive | 25:19:07 | 26:13:20 | 23:20:25 | 32:13:27 | 0 |

### s2-robust/best_real_242449
| day | rigid | proactive | Δ | adopt/replans | reactive | Δ | adopt/replans |
|---|---|---|---|---|---|---|---|
| 2026-09-09 | 31:14:28 | 28:55:54 | -138m | 2/22 | 28:55:54 | -138m | 1/6 |
| 2026-09-21 | 27:56:06 | 27:56:06 |  0m | 1/17 | 27:56:06 |  0m | 0/8 |
| 2026-10-05 | 29:11:02 | 29:11:02 |  0m | 0/18 | 29:11:02 |  0m | 0/7 |
| 2026-10-09 | 26:10:28 | 26:10:28 |  0m | 0/15 | 26:10:28 |  0m | 0/4 |
| 2026-10-15 | 29:11:33 | 29:11:33 |  0m | 0/17 | 29:11:33 |  0m | 0/4 |
| 2026-10-30 | 24:05:27 | 24:05:27 |  0m | 0/11 | 24:05:27 |  0m | 0/5 |
| 2026-11-09 | 24:41:18 | 24:41:18 |  0m | 0/29 | 24:41:18 |  0m | 0/9 |
| 2026-11-18 | 23:52:56 | 23:52:56 |  0m | 1/19 | 23:52:56 |  0m | 0/5 |
| 2026-11-23 | 35:18:13 | 35:18:13 |  0m | 0/14 | 35:18:13 |  0m | 0/6 |
| 2026-11-30 | 30:08:39 | 30:08:39 |  0m | 2/20 | 30:08:39 |  0m | 0/9 |
| 2026-12-09 | 27:19:17 | 27:19:17 |  0m | 0/19 | 27:19:17 |  0m | 0/6 |

| policy | 25th pct (1-in-4) | median | best | worst complete | incomplete |
|---|---|---|---|---|---|
| rigid | 26:10:28 | 27:56:06 | 23:52:56 | 35:18:13 | 0 |
| proactive | 26:10:28 | 27:56:06 | 23:52:56 | 35:18:13 | 0 |
| reactive | 26:10:28 | 27:56:06 | 23:52:56 | 35:18:13 | 0 |

## Results, v1 (first honest val run: mean guard, agree 75 %, margin 300 s)

### Champion m1-bronx/best_224300
| day | rigid | proactive | Δ | adopt/replans | reactive | Δ | adopt/replans |
|---|---|---|---|---|---|---|---|
| 2026-09-09 | 29:29:54 | 29:29:54 |  0m | 0/17 | 29:29:54 |  0m | 0/6 |
| 2026-09-21 | 27:45:15 | 27:45:15 |  0m | 0/17 | 27:45:15 |  0m | 0/5 |
| 2026-10-05 | 27:33:00 | 27:33:00 |  0m | 0/9 | 27:33:00 |  0m | 0/4 |
| 2026-10-09 | INCOMPLETE | INCOMPLETE |   n/a | 1/18 | INCOMPLETE |   n/a | 0/8 |
| 2026-10-15 | 30:18:53 | 30:18:53 |  0m | 0/8 | 30:18:53 |  0m | 0/3 |
| 2026-10-30 | 26:05:54 | 26:05:54 |  0m | 0/9 | 26:05:54 |  0m | 0/0 |
| 2026-11-09 | 28:40:39 | 28:40:39 |  0m | 0/14 | 28:40:39 |  0m | 0/7 |
| 2026-11-18 | 28:31:41 | 28:31:41 |  0m | 0/15 | 28:31:41 |  0m | 0/12 |
| 2026-11-23 | 31:23:38 | 31:23:38 |  0m | 0/9 | 31:23:38 |  0m | 0/7 |
| 2026-11-30 | 30:11:39 | 30:11:39 |  0m | 0/19 | 30:11:39 |  0m | 0/10 |
| 2026-12-09 | 23:18:15 | 23:18:15 |  0m | 0/9 | 23:18:15 |  0m | 0/1 |

| policy | 25th pct (1-in-4) | median | best | worst complete | incomplete |
|---|---|---|---|---|---|
| rigid | 27:45:15 | 28:40:39 | 23:18:15 | 31:23:38 | 1 |
| proactive | 27:45:15 | 28:40:39 | 23:18:15 | 31:23:38 | 1 |
| reactive | 27:45:15 | 28:40:39 | 23:18:15 | 31:23:38 | 1 |

### rd1-november/best_real_274137
| day | rigid | proactive | Δ | adopt/replans | reactive | Δ | adopt/replans |
|---|---|---|---|---|---|---|---|
| 2026-09-09 | 29:19:55 | 29:30:35 | +10m | 1/23 | 29:19:55 |  0m | 0/8 |
| 2026-09-21 | 27:01:45 | 27:01:45 |  0m | 0/16 | 27:01:45 |  0m | 0/8 |
| 2026-10-05 | 26:49:52 | 26:49:52 |  0m | 0/19 | 26:49:52 |  0m | 0/5 |
| 2026-10-09 | 25:30:58 | 25:30:58 |  0m | 0/14 | 25:30:58 |  0m | 0/4 |
| 2026-10-15 | 26:13:20 | 25:35:10 | -38m | 1/17 | 26:13:20 |  0m | 0/4 |
| 2026-10-30 | 23:36:19 | 23:48:53 | +12m | 1/10 | 23:48:53 | +12m | 1/3 |
| 2026-11-09 | 24:15:20 | 24:11:05 | -4m | 1/27 | 24:11:05 | -4m | 1/7 |
| 2026-11-18 | 25:19:07 | 25:19:07 |  0m | 0/25 | 25:19:07 |  0m | 0/7 |
| 2026-11-23 | 32:13:27 | 31:15:15 | -58m | 1/23 | 32:13:27 |  0m | 0/5 |
| 2026-11-30 | 31:28:17 | 31:28:17 |  0m | 0/18 | 31:28:17 |  0m | 0/6 |
| 2026-12-09 | 23:56:56 | 23:41:30 | -15m | 1/30 | 23:41:30 | -15m | 1/8 |

| policy | 25th pct (1-in-4) | median | best | worst complete | incomplete |
|---|---|---|---|---|---|
| rigid | 25:19:07 | 26:13:20 | 23:36:19 | 32:13:27 | 0 |
| proactive | 25:19:07 | 25:35:10 | 23:41:30 | 31:28:17 | 0 |
| reactive | 25:19:07 | 26:13:20 | 23:41:30 | 32:13:27 | 0 |

### s2-robust/best_real_242449
| day | rigid | proactive | Δ | adopt/replans | reactive | Δ | adopt/replans |
|---|---|---|---|---|---|---|---|
| 2026-09-09 | 31:14:28 | 31:14:28 |  0m | 0/26 | 28:55:54 | -138m | 1/6 |
| 2026-09-21 | 27:56:06 | 28:45:28 | +49m | 1/19 | 27:56:06 |  0m | 0/8 |
| 2026-10-05 | 29:11:02 | 29:11:02 |  0m | 0/18 | 29:11:02 |  0m | 0/7 |
| 2026-10-09 | 26:10:28 | 26:10:28 |  0m | 0/15 | 26:10:28 |  0m | 0/4 |
| 2026-10-15 | 29:11:33 | 29:11:33 |  0m | 0/17 | 29:11:33 |  0m | 0/4 |
| 2026-10-30 | 24:05:27 | 24:05:27 |  0m | 0/11 | 24:05:27 |  0m | 0/5 |
| 2026-11-09 | 24:41:18 | 24:41:18 |  0m | 0/29 | 24:41:18 |  0m | 0/9 |
| 2026-11-18 | 23:52:56 | 23:52:56 |  0m | 1/20 | 23:52:56 |  0m | 0/5 |
| 2026-11-23 | 35:18:13 | 35:18:13 |  0m | 0/14 | 35:18:13 |  0m | 0/6 |
| 2026-11-30 | 30:08:39 | 30:08:39 |  0m | 2/21 | 30:08:39 |  0m | 0/9 |
| 2026-12-09 | 27:19:17 | 27:19:17 |  0m | 0/19 | 27:19:17 |  0m | 0/6 |

| policy | 25th pct (1-in-4) | median | best | worst complete | incomplete |
|---|---|---|---|---|---|
| rigid | 26:10:28 | 27:56:06 | 23:52:56 | 35:18:13 | 0 |
| proactive | 26:10:28 | 28:45:28 | 23:52:56 | 35:18:13 | 0 |
| reactive | 26:10:28 | 27:56:06 | 23:52:56 | 35:18:13 | 0 |

## What I tried and what it showed (honest log)
1. **Timetable beyond H with the old adoption rule** (no full-decode guard). On s2, 11-02 (fit day): rigid 24:20:38 → live 28:50:55. It adopted 14 times, each promising savings that never came. Discarded.
2. **Mean over other recorded days, full decode for every candidate.** On s2, 11-02: 28:28:57. The forecast days themselves range from 24:56 to 30:29 for the same plan, so candidates "win" by dodging one forecast day's own disruption hours later. Discarded.
3. **Cheap scoring + full-decode guard + agreement guard (v1).** Safe on 3 fit days (09-10, 11-02, 12-08) × 3 routes: 0 losses, 2 gains of 21–24 min, both on rd1.
   - A looser version (agree 50 %, margin 180 s, 2 s search) was clearly worse on the same fit days: losses of +19, +57, +61 and +29 min, mostly from getting off mid-ride. Dropped.
   - v1 on val: rd1 median −38 min, best of the gains −58 min, but losses of +49 min (s2 09-21) and +10 to +12 min.
4. **v2** (median guard, same-window set, 2 more move types, agree 67 %, margin 240 s).
   - Motivated by a diagnosis on fit day 11-02 for the champion: forecasts there were dominated by failed decodes, and the cheap score was being gamed.
   - **Disclosure:** v2 was designed after I had already seen the v1 val numbers (the coordinator asked for a looser rule and a wider move set). Its fit-day check was cut short when the batch was killed for load. So v2's val numbers are not fully held-out in spirit.
   - v2 val: no loss over 10 min for proactive. The +49 min s2 loss became 0, and s2 09-09 became −138 min. rd1 11-23's −58 min became 0, and rd1 10-30 went from +12 to −15.

## Why the champion route doesn't move, and what to try next
In the champion trace I inspected (fit day 11-02, verbose `LIVE_V=1`), almost every replan was rejected by the guard: the alternative was better in at most 1 of the 6 forecast days. The route's legs are tightly chained, and a local reorder of the next 25 legs nearly always costs more later than it saves now. Ideas, untested:
- Score candidates on more forecast days (K = 12) using the time to cover the same station set rather than finish time. This would cut forecast noise further.
- Let the runner switch to a pre-computed alternative tail (an RSA-searched variant for the hours from now to the end) instead of re-ordering locally.
- Model transfer-time uncertainty in the replay. Today a 30 s connection always succeeds in replay, so the "tight" trigger cannot pay off: it only starts a search.
