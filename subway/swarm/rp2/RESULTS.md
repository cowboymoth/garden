# rp2: monotone replay + proactive full re-solve replanner

**Bottom line**
- **Step 1 (monotone replay): fixed, with a cost.** If the route is expanded into explicit legs and run literally, arriving earlier never makes the finish later: **0 violations in 405 ordered pairs**. The old executor had 18, and explicit legs on the old executor had 36. The cost: on real days, a fully literal rigid plan is often slower than the old adaptive replay.
- **Step 2 (full re-solve): built, runs within the information limit (leak=0 on every run), and it HURTS.** In every configuration screened (10 route-days with robust scoring, plus the earlier screens), the re-solve made the median day worse by 1–2 h or more, and often left the run INCOMPLETE. The calibration log shows why: the gains the forecast promised did not happen on the real day (e.g. champion 11-25: promised +1117 min summed over adoptions, realized −638 min). **Recommendation: do not use it as-is. Use the rigid explicit plan.** See "Why it fails" below.
- I did NOT run the full 3-route × 13-day table with a final config, because the screening already showed a clear loss. The only full-table numbers are a partial v1 run (champion, 6 val days) further down.

All numbers come from runs of `swarm/rp2/solver` (calibrated model: 472 stations via `stAlias`, `-chg 30`, `WALK_OVR=swarm/calib/percepta_walks.json`). Elapsed time = first train → last new station.

## Build / safety
- `cd swarm/rp2 && go build -o solver solver.go`. This is swarm/rp/solver.go plus the two calibration pieces from ./solver.go (stAlias merge in load() + stIdx alias loop; walkOvr footpath override), plus the code below.
- The rp2 binary is **replay-only**. It calls `runtime.GOMAXPROCS(1)` itself and exits unless `PLAN=1` and `-legs` are both given. This was added after a zsh mistake: `env $C` is not word-split in zsh, so PLAN/LIVE/GOMAXPROCS were never set and the full GRASP/SA search ran at 300% CPU for about 40 s before the coordinator killed it. No output from it was used, and plan.json was not touched. The re-solve uses no goroutines.
- Launch scripts use explicit `export`s: `run1.sh` (one process), `screen.sh`, `runall.sh` (at most 6 processes; a new one starts only when the 1-minute load is under 14).

## Step 1: monotone replay
**The bug:** between legs, `execLeg` relocates by the fastest path. Arriving earlier can change that path and the visited set, so later legs get skipped or ridden for nothing. Reproduced: hd3 Nov-25 route on realday/2026-11-25 gives 21:25:52 at -chg 120 and 25:59:55 at -chg 30 (475-station model). In the calibrated model it gives 25:07:13 and 25:59:55.

**The fix** (`XEXEC`, on by default; code in the "MONOTONE REPLAY" block):
- (a) **`expandLegs`**: decode the route once with the old executor and write every ride as an explicit leg. PLAN mode decodes on the main world. LIVE/batch mode decodes on the published timetable at `EXPAND_CHG` (default = -chg). It also records each planned ride's stops in `planStops`.
- (b) **`execLegX`**:
  - **Getting to a leg's start:** walk if there is a footpath. A fastest-path ride is used only if there is no footpath, or if it beats the walk by more than `X_SLACK` s.
  - **Skipping a leg that adds no new station:** only if walking straight to the next leg's start is no later than riding it.
  - **Boarding:** take the earliest-arriving train that still stops at every needed planned stop.
  - **`X_WAIT` (default 1800):** if the planned train is more than 30 min away, the leg counts as broken today and is skipped.
- Nov-25 check, expanded at chg 120: 25:07:13 at -chg 120, 60 and 30, i.e. monotone.

**(c) Test:** `MONO_TEST=1`. 3 routes × 5 clean days (09-10, 10-14, 11-02, 11-25, 12-08) × start shift −5/−2/0 min × -chg 120/60/30, expanded on the timetable at chg 30. A violation is a run that starts no later and has a change time no longer, but finishes more than 3 min later (absolute clock). Checked with `python3 mono.py DIR/mono_*.txt`.

| executor | violations / 405 pairs | worst |
|---|---|---|
| raw legs, old executor (before) | 18 | +13:51 |
| explicit legs, old executor | 36 | +1:08:55 |
| **explicit, strict literal** (`X_WAIT=999999 X_SLACK=240`, dir mono_strict) | **0** | 0 |
| explicit, with "broken-leg" skip (`X_WAIT=1800`, dir mono240w1800) | 24 (2 route-days, both 10-14) | +1:12:03 |

Level cost at chg 30, shift 0. Columns are days 09-10, 10-14, 11-02, 11-25, 12-08.

| route | old executor | strict literal | X_WAIT=1800 |
|---|---|---|---|
| champion m1-bronx/224300 | 30:34 29:43 26:06 22:27 23:52 | 30:34 28:47 25:22 24:08 23:52 | 28:14 28:49 27:31 23:30 23:52 |
| struct/243153 | 24:58 24:48 25:07 25:54 24:05 | 27:39 29:49 27:22 27:41 24:05 | 26:16 28:02 26:28 25:51 24:05 |
| s2-robust/242449 | 26:51 28:00 25:08 28:37 27:24 | 28:49 38:28 29:30 31:35 26:28 | 27:07 28:50 26:18 25:39 25:55 |

Reading: strict literal execution is exactly monotone, but on disrupted real days it gives up the old executor's ad-hoc rerouting. That adaptivity is what the re-solver was meant to supply. Command:
```
X_WAIT=999999 X_SLACK=240 MONO_TEST=1 LIVE=1 LIVE_TESTS=2026-09-10,2026-10-14,2026-11-02,2026-11-25,2026-12-08 EXPAND_CHG=30 \
WALK_OVR=swarm/calib/percepta_walks.json GTFS_DIR=realday/2026-09-10 NOCOPY=1 PLAN=1 COMPLETE=1 nice ./swarm/rp2/solver -chg 30 -legs ROUTE.legs
```

## Step 2: proactive full re-solve (`LIVE_MODES=resolve`, code in the "PROACTIVE FULL RE-SOLVE" block)
- **Plan:** the runner replays real day D (`wMain` = D only) and always holds explicit legs for the rest of the day. The plan starts as the route expanded on the timetable.
- **Triggers:** checked at every leg boundary, and at stops while riding (every `RS_RIDE_EVERY`=180 s).
  - `fail`: the next 2 legs end more than 120 s later than promised.
  - `tight`: adding 90 s per change makes them more than 2 min later (fires once per connection, with a 15-min cooldown).
  - `slip`: the world-0 forecast finish slipped by more than 180 s.
- **Re-solve (`resolveFrom`):** simulated annealing with rsaMutate's moves (stop patterns from the timetable, no start-time shift, moves concentrated on the next 40 legs) over the WHOLE remaining plan. It starts from the runner's exact state (position, clock, visited set, current train). If the adopted plan does not start with the rest of the current ride, the runner gets off at the current stop.
  - Budget: `RS_MS` per re-solve, `RS_MAX` re-solves per day. About 100–150 s per day at 8–10 s × 12–15.
  - The winner is re-expanded into explicit legs in world 0.
- **Robust options (coordinator's fixes 1, 3, 4):**
  - `RS_NPERT=4`: four copies of the forecast world, where every stop time beyond the live window gets a random delay (per line 0–2 min + per trip 0–2 min, fixed seeds).
  - `RS_SD=50`: score = mean + 0.5·SD.
  - Adopt only if every copy covers all 472 stations, and only if the gain is over `RS_ADOPT`=300 s.
  - Every adoption prints a `CAL` line: forecast gain vs realized gain. The realized gain replays the old and new plans on the real day from that moment. This is for measurement only and never feeds a decision.
  - Fix 2 (margin penalty) was not implemented separately. The delay copies are meant to cover knife-edge connections.
- **Other modes:** `RS_OBJ=regret` = the plan must improve in every world. `LIVE_K>0` = forecast with other recorded days instead of the timetable.

### How the information limit is enforced
- **Forecast worlds:** `buildLive(now, fut)` is unchanged from swarm/rp.
  - Real-day trains are included only if they left their first stop before E = now + 25 min.
  - Recorded times are copied only before E. After E, times are projected with the timetable's median segment run times.
  - Beyond E the world is the timetable (`LIVE_K=0`, used for all reported resolve runs) or other recorded days.
- **Audit:** every build re-checks every real trip. Every resolve run printed **leak=0**.
- **Mutations:** `resolveMutate` points rsaMutate at the timetable, so endpoint moves never read real-day stop patterns.
- **Caveat (shared with rigid, same as swarm/rp):** the executor on the replayed day uses that day's own midday leg pattern (`canon`) for skip and need decisions.

### Screening results (rigid old executor / rigid explicit / resolve)
**Robust config** (`RS_NPERT=4 RS_SD=50 RS_DELAY=240 RS_ADOPT=300 RS_MS=8000 RS_MAX=12`, `LIVE_K=0`; dir `rob/`, run via `screen.sh`):

| route | day | rigid | rigid explicit | resolve | forecast vs realized gain (sum over adoptions) |
|---|---|---|---|---|---|
| champion | 09-21 | 27:45:15 | 27:46:44 | INCOMPLETE | +6723 m / −3026 m |
| champion | 10-14 (fit) | 29:43:45 | 28:49:13 | 39:10:10 | +728 / −621 |
| champion | 10-30 | 25:45:02 | 23:23:23 | 24:43:00 | +22 / −80 |
| champion | 11-25 (fit) | 22:27:05 | 23:30:13 | 35:40:47 | +1117 / −638 |
| champion | 12-09 | 23:18:15 | 23:18:15 | 25:23:48 | +48 / −126 |
| struct | 09-21 | 27:25:10 | 28:46:23 | INCOMPLETE | +9723 / −2799 |
| struct | 10-14 (fit) | 24:48:35 | 26:24:30 | 28:46:53 | +506 / −142 |
| struct | 10-30 | 23:17:31 | 23:57:00 | 26:07:20 | +87 / −130 |
| struct | 11-25 (fit) | 25:54:37 | 25:51:35 | 27:31:37 | +1118 / −88 |
| struct | 12-09 | 24:00:07 | 23:36:17 | INCOMPLETE | +6361 / −3409 |

**Earlier configs:**
- **v1** (timetable future, mean score, adopt > 60 s, 6–10 s, dirs `scr/`, `final/`, `tryB.txt`):
  - Champion: 11-25 22:27 → **21:56** (the only win). 10-30 equals rigid explicit (23:23).
  - Champion losses: 09-21 29:17; 12-09 29:41; 09-09, 10-05, 10-14 and 10-15 INCOMPLETE.
  - Struct: 09-21 and 10-30 INCOMPLETE.
- **3 other recorded days as the future world** (`tryA.txt`): champion 11-25 → 38:07.
- Partial full-table v1 run, champion only, 6 val days (`final/`): rigid 1-in-4 27:33, median 29:18; resolve 4 of 6 INCOMPLETE.
- The full 3 routes × 13 days (val + 11-17 + 09-04) table was stopped and not completed, because screening showed a clear loss.

### Why it fails (the honest diagnosis)
- **The forecast is badly miscalibrated.** Across the 73 robust-run adoptions, every forecast gain was positive by construction, but the realized gain was negative 37 times, positive 25 times and zero 11 times. The summed realized gain per route-day is negative on all 10 route-days (table above). In the robust run, the first adoption on champion 11-25 (03:30) promised +28 min and realized −11 h. In the v1 config the very first re-solve of that day (03:02) promised +19 min and realized −89 min.
- **A timetable-shaped future rewards plans the real days punish.** The routes were searched on real days. A 10 s search scored against a timetable-shaped future undoes that robustness, and random 0–4 min delays do not capture the systematic ways real days differ.
- **Some forecast gains are enormous (+100 h).** The current plan looked "hopeless" in the forecast world while doing fine in reality. That is a second sign of forecast-world artifacts I did not have time to track down. Likely suspects: legs whose explicit train exists in one world but not the other, and 4-hour relocation waits.
- **Other recorded days as the future are too noisy.** That gives the "dodge one day's disruption" effect already seen in swarm/rp.
- **Next steps (untested):**
  - Score candidates on many real fit days (12 or more) with the regret objective, and only over the next 2–3 h. Do not decode to the end of the day.
  - Restrict moves to re-routing the next connection or two, not a full re-solve.
  - Track down the forecast-hopeless artifact first: it pollutes every decision.

## GTFS-RT interface (for the live shadow run)
- `type Pred{Trip, Route string; Dir int8; Stops []PredStop{Stop string; Arr, Dep int32}}`. Times are seconds after service-day midnight. Stop IDs are parent or child IDs.
- `buildPredWorld(now, preds, fut, horizon)` returns a forecast world made of the feed's trains (predicted times, nothing invented past the feed's last stop), plus the trains of `fut` starting at or after now+horizon.
- Hook it in with `liveBuilder = func(now int32, f *World) *World { return buildPredWorld(now, latestPreds(), f, 0) }`. evalResolve and resolveFrom then plan on the feed. Untested against a real feed: the parser is being built separately in live/.

## Files
- `solver.go`, `solver`: the code above.
- `mono.py`: monotonicity checker. Data: `mono_strict/`, `mono240w1800/`, `mono240w3600/`, `mono60/`.
- `summ.py DIR`: per-day table. Data: `rob/` (robust screen), `rob_v1log/` (v1 config with CAL logging), `scr/`, `final/` (partial v1), `try*.txt`.
- `run1.sh`, `screen.sh`, `runall.sh`: launchers.

---------------------------------------------------------------------------------------------------------

# Round 2 (Dec 16): patched adaptive replay (Part A) and switch replanner (Part B)

**Bottom line (11 held-out val days):**
- **Champion (m1-bronx/224300):** patched-old beats rigid-old by a lot.
  - 1-in-4 day: **23:59:58 vs 27:33:00**. Median: **26:34:57 vs 29:18:19**. Best day: 23:18:15 for both.
  - On this route the patch gives exactly the "rigid explicit" result on every day. The champion's legs are already explicit (53 rides), so the gain comes from the explicit executor: it skips a leg whose planned train is more than 30 min away, requires the planned stops when boarding, and prefers walking. The lookahead almost never prefers greedy.
- **Struct (243153):** patched-old is the best policy.
  - 1-in-4: **23:55:20** (rigid-old 24:00:07, rigid explicit 23:57:00).
  - Median: **25:39:43** (26:13:27 / 26:38:25). Best: 23:17:31.
  - It loses to rigid-old on 3 days (09-09 +35 min, 09-21 +88 min, 10-09 +18 min) and wins big on 10-15 (−2:25), 11-23 (−4:07) and 11-30 (−3:46).
- **Switch replanner ≈ patched.** Precomputed alternates were taken at most once per day and never changed a finish time. The 3-leg lookahead (about 70 min on these routes, 20–25 min per leg) mostly looks past the 25-min live window into the timetable, so validated alternates rarely look better there.
- **Static polish** (always take the fit-day-validated alternates) **does not transfer**. Fit-day mean improved 4–25 min, but on val it is no better than rigid-old: champion median 29:18:19, struct 1-in-4 24:11:56 (worse). On the screen days it cost up to +5 h on one day. This is the optimizer's curse again.
- No policy is near 21:14:42 on any val day. The best val day is 23:17:31.
- **Monotonicity (405-pair test):** patched-old has 24 violations (2 route-days: champion 10-14, s2 09-10; worst +1:58). The old replay has 18 (worst +14 m) and strict literal has 0. The patch does NOT make the adaptive replay monotone. The violations come from the explicit executor's 30-min "broken leg" rule (`X_WAIT`), a threshold that can flip with arrival time.
- Every run printed **leak=0**.

## What was built
- **`evalSwitch`** (LIVE_MODES=patched / switch). At each raw leg i the runner has these options:
  - P = the planned connection: the explicit rides the timetable decode used for leg i (`expandGroups`), run literally.
  - G = the old greedy `execLeg`.
  - (switch only) precomputed alternative blocks at this leg.
- **How it chooses:** each option is simulated through the next `LA_LEGS`=3 legs (old executor after the option) in forecast world 0 (live window H = 25 min + timetable). Inside the lookahead every change gets `LA_PAD`=60 s extra, because the feed agent measured live predictions to be optimistic by 45–65 s. The earliest finish with at least as many stations wins, and ties go to P. The chosen action is then executed on the real day for leg i only.
- **`swPrep`** (offline, fit-day pool only, 12 evenly spaced fit days; for 11-17 and 09-04 the pool excludes them):
  - Picks risky legs by per-leg lag vs the timetable, summed over the pool.
  - Generates same-length block edits there (adjacent swaps, single flips, reversed block, alternate line).
  - Keeps up to 3 per point that are never more than 15 min worse on any fit day and better on at least one.
  - The polish step applies them jointly, keeping each only if the fit-day mean improves.
- **Variant tested on the screen days:** LA_PAD=0 with LA_LEGS=2. Same picture: greedy is chosen 0–3 times a day.

## Per-day tables (val + the two fit days; from swfinal/)

### best_224300
| day | rigid-old | rigid explicit | patched-old | switch | static polish | alts used |
|---|---|---|---|---|---|---|
| 2026-09-09 | 29:18:19 | 28:49:43 | 28:49:43 | 28:49:43 | 29:18:19 | 1 |
| 2026-09-21 | 27:45:15 | 27:46:44 | 27:46:44 | 27:46:44 | 26:29:11 | 0 |
| 2026-10-05 | 27:33:00 | 26:34:57 | 26:34:57 | 26:34:57 | 26:29:14 | 0 |
| 2026-10-09 | INCOMPLETE | INCOMPLETE | INCOMPLETE | INCOMPLETE | INCOMPLETE | 0 |
| 2026-10-15 | 30:18:53 | 28:17:58 | 28:17:58 | 28:17:58 | 29:39:00 | 0 |
| 2026-10-30 | 25:45:02 | 23:23:23 | 23:23:23 | 23:23:23 | 25:45:02 | 1 |
| 2026-11-09 | 29:34:43 | 26:28:42 | 26:28:42 | 26:28:42 | 29:45:21 | 0 |
| 2026-11-18 | 28:31:41 | 27:04:44 | 27:04:44 | 27:04:44 | 28:31:41 | 0 |
| 2026-11-23 | 32:21:29 | 25:20:45 | 25:20:45 | 25:20:45 | 30:04:30 | 0 |
| 2026-11-30 | 30:35:15 | 23:59:58 | 23:59:58 | 23:59:58 | 29:49:59 | 0 |
| 2026-12-09 | 23:18:15 | 23:18:15 | 23:18:15 | 23:18:15 | 23:18:15 | 0 |
| 2026-11-17 (fit) | 25:20:37 | 27:05:20 | 27:05:20 | 27:05:20 | 25:20:37 | 1 |
| 2026-09-04 (fit) | 22:49:21 | 22:49:21 | 22:49:21 | 22:49:21 | 22:49:21 | 0 |

| policy (11 val days) | 1-in-4 (25th pct) | median | best | incomplete |
|---|---|---|---|---|
| rigid-old | 27:33:00 | 29:18:19 | 23:18:15 | 1 |
| rigid explicit | 23:59:58 | 26:34:57 | 23:18:15 | 1 |
| patched-old | 23:59:58 | 26:34:57 | 23:18:15 | 1 |
| switch | 23:59:58 | 26:34:57 | 23:18:15 | 1 |
| static polish | 26:29:11 | 29:18:19 | 23:18:15 | 1 |

### best_243153
| day | rigid-old | rigid explicit | patched-old | switch | static polish | alts used |
|---|---|---|---|---|---|---|
| 2026-09-09 | 28:55:54 | 29:38:45 | 29:30:50 | 29:30:50 | 28:55:54 | 0 |
| 2026-09-21 | 27:25:10 | 28:46:23 | 28:53:30 | 28:53:30 | 27:25:10 | 1 |
| 2026-10-05 | 26:13:27 | 26:53:27 | 26:02:57 | 26:02:57 | 26:13:27 | 0 |
| 2026-10-09 | 23:42:29 | 24:00:19 | 24:00:19 | 24:00:19 | 23:42:29 | 0 |
| 2026-10-15 | 28:04:23 | 26:38:25 | 25:39:43 | 25:39:43 | 28:04:23 | 0 |
| 2026-10-30 | 23:17:31 | 23:57:00 | 23:17:31 | 23:17:31 | 23:17:31 | 0 |
| 2026-11-09 | 24:53:50 | 23:55:20 | 23:55:20 | 23:55:20 | 24:53:50 | 0 |
| 2026-11-18 | 24:11:56 | 24:36:01 | 24:11:56 | 24:11:56 | 24:11:56 | 0 |
| 2026-11-23 | 32:13:47 | 28:36:42 | 28:06:17 | 28:06:17 | 32:13:47 | 0 |
| 2026-11-30 | 30:47:14 | 29:42:20 | 27:01:05 | 27:01:05 | 30:47:14 | 0 |
| 2026-12-09 | 24:00:07 | 23:36:17 | 23:36:17 | 23:36:17 | 24:39:20 | 0 |
| 2026-11-17 (fit) | 23:26:21 | 24:11:35 | 24:11:35 | 24:11:35 | 23:26:21 | 0 |
| 2026-09-04 (fit) | 23:59:15 | 22:37:45 | 22:37:45 | 22:37:45 | 23:59:15 | 0 |

| policy (11 val days) | 1-in-4 (25th pct) | median | best | incomplete |
|---|---|---|---|---|
| rigid-old | 24:00:07 | 26:13:27 | 23:17:31 | 0 |
| rigid explicit | 23:57:00 | 26:38:25 | 23:36:17 | 0 |
| patched-old | 23:55:20 | 25:39:43 | 23:17:31 | 0 |
| switch | 23:55:20 | 25:39:43 | 23:17:31 | 0 |
| static polish | 24:11:56 | 26:13:27 | 23:17:31 | 0 |

## Commands
```
V=$(grep -v '^#' realday/days_cleanval.txt | paste -sd, -); F=$(grep -v '^#' realday/days_cleanfit.txt | paste -sd, -)
swarm/rp2/run1.sh swarm/rp2/swfinal/val_best_224300.txt swarm/m1-bronx/best_224300.legs $V "$F" LIVE_K=12 LIVE_FUT=timetable LIVE_MODES=patched,switch,polish
swarm/rp2/run1.sh swarm/rp2/swfinal/fit2_best_224300.txt swarm/m1-bronx/best_224300.legs 2026-11-17,2026-09-04 "$(cat swarm/rp2/pool_tune.txt)" LIVE_K=12 LIVE_FUT=timetable LIVE_MODES=patched,switch,polish
python3 swarm/rp2/summ2.py swarm/rp2/swfinal
# monotonicity: MONO_CFGS=raw+old,patched MONO_TEST=1 ... (see Step 1), results in monoA/
```
The same commands work for struct (swap in the route file). One process per command, about 2 min each. All 4 ran at once and load stayed under 9.
Screening files: sw/scr_*.txt (LA 3, pad 60) and sw/scr2_*.txt (LA 2, pad 0, polish).

## Recommendation
Use **patched-old** (equivalently "rigid explicit" for the champion) as the replay policy. The cheap explicit-executor rules (skip a broken leg, board a train that makes the planned stops) are where the val gain comes from, not the lookahead and not the alternates. Long-horizon or fit-day-optimized changes (full re-solve, static polish) keep failing to transfer to held-out days.
