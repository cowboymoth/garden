# FRAGILE.md: where the real-day leader loses time (s2-robust)

Plan studied: `swarm/rd1-upside/best_real_260138.legs`. Timetable decode: 22:47:30 (02:42 -> +1 01:29:30).
Method: each day's real timeline is compared with the timetable timeline (`./solver` PLAN mode, with and without
GTFS_DIR), ride by ride. **Lateness** = real arrival minus timetable arrival. The loss charged to a ride is how
much lateness *grew* during it. That growth is split into **wait** (between the previous arrival and this
boarding, i.e. a missed connection or a headway) and **ride** (in-train time longer than the timetable).
Only positive growth is summed, so a later catch-up does not cancel an earlier miss. The `net` column is the
signed sum.
Tools: `frag.py` (ranking), `matrix.py` (per-day loss and real boarding time), `sweep.py` (end-of-day sweep),
`deps.py` / `skipchk.py` (real departures and skipped stops). Full tables: `out/frag_leader_train22.txt`,
`out/frag_lead_ex1106.txt`, `out/frag_best_test.txt`.

Nov 6 is left out of the ranking because it is a data artifact (see below), so there are 22 train days.
"ride #" is the ride index in the timetable timeline, not the leg index.

## Ranking: total minutes lost across the 22 valid train days (leader)

| # | ride (timetable board) | total min | wait / ride | days >5 min | median | worst | what is going on |
|---|---|---|---|---|---|---|---|
| 1 | N Coney Island -> 45 St (+1 00:36) | **898** | 870 / 28 | 15 | 10 | 321 | Night headways are ~20 min, so a typical miss costs 10-20 min. **Cliff:** only the late-night N stops at 45 St, and the daytime N runs express on 4 Av. A runner who reaches Coney after the night service ends waits hours (11-23: 228, 11-24: 321, 12-02: 204). |
| 2 | 4 Woodlawn -> 138 St-GC (10:50) | **631** | 601 / 29 | 12 | 6 | 329 | Normally a ~6 min headway slip. 11-24: a real Jerome express GO (09:30-14:30, 176 St..161 St skipped) plus one mislabelled dir-0 trip that the leg locks onto, so it waits until 16:45. 11-25: no 4 trains from Woodlawn to 138 St recorded 10:00-14:00 (+188). |
| 3 | FS Prospect Park -> Franklin Av (19:51) | **548** | 548 / 0 | 16 | 10 | 122 | The 3-minute Q->FS transfer. When the runner arrives at ~00:00-02:00 (bad days) the FS runs every 20+ min (11-23 +119, 11-25 +122, 11-03 +66). |
| 4 | A Lefferts -> Euclid (03:59) | **382** | 378 / 4 | 14 | 16 | 82 | Real GO: the Lefferts shuttle did not run 02:00-05:00 on 11-03/04/05 and 11-16 (+41 to +82). On 11-17..20 the 03:55 left 4 min early, before the runner's 03:58:41 arrival on foot. The plan's walk margin is only 1:49. |
| 5 | N Astoria-Ditmars -> 36 St (22:59) | **368** | 211 / 157 | 19 | 17 | 32 | The Percepta local N. The runner reaches it at 23:30-06:00 real time. Waits plus slower night running (+157 min of in-train time across days). |
| 6 | GS Times Sq -> Grand Central (18:07) | 343 | 341 / 1 | 1 | 0 | 335 | A single day (11-24: the runner arrived after midnight, and the GS does not run overnight). |
| 7 | W Queensboro Plaza -> Ditmars (22:45) | 304 | 292 / 12 | 18 | 11 | 35 | Late-evening W/N headways. |
| 8 | H Rockaway Park -> Broad Channel (03:20) | 266 | 261 / 6 | 6 | 1 | 112 | Real: no overnight H recorded on 11-23 and 11-30 (first train 05:10). |
| 9 | 3 Franklin Av -> New Lots (12:48) | 262 | 225 / 37 | 6 | 4 | 190 | 12-04 (+190). |
| 10 | L Canarsie -> 8 Av (13:28) | 240 | 200 / 40 | 4 | 3 | 95 | 12-01 (+95), 12-02 (+52). |

**Good days only.** The 12 best days set the 25th-percentile and median scores. On those days the order changes:
A Lefferts->Euclid 223 min, N Ditmars->36 St 177, W QBP->Ditmars 128, D 36 St->Coney 127, A Euclid->Inwood 124,
N Coney->45 St 108. So on good days the losses come from (a) the overnight Rockaway/Lefferts/A chain before
05:30 and (b) the night tail after 23:00.

**Lateness profile (leader, median across days):** +2 min by 03:30, +40 by 04:30 (the Lefferts and A chain),
+45 by 11:00, +55-90 through the afternoon, +95-110 by 19:00-20:00, then +120-180 in the night tail
(the `late_med` column in out/frag_lead_ex1106.txt). About a quarter of the final lag is already in place by Inwood at 05:35.

**End-of-day sweep (stations a leg missed, picked up after the last leg):** this adds 0 min on 11/22 days,
and 25-280 min on the others. Recurring causes: J28-J31 (the midday Manhattan-bound J skip), the Brighton or West End
local skipped by an express-running Q or D, and R 4 Av local stations.

**Test days only (Dec 7-11): a new failure that is not in the train set.** On Mon-Thu nights Dec 7-10 the R did
not run in Bay Ridge between about 00:00 and 05:25. The last leg, `R 45 St -> Bay Ridge-95 St`, waits 62-142 min on 4 of the 5 test
days. That is why the test scores are about 2 h worse than train. The plan reaches Bay Ridge at about 02:00-04:00 real time,
so any plan that ends on the overnight R is exposed to this GO.
I tried an evening Bay Ridge detour (`v/rbr1.legs`: N Coney->59 St, R 59 St->95 St before the F). It helped
2 test days but hurt train badly: p25 26:06 against 24:25. Rejected.

## Nov 6 verdict: DATA/TOOL ARTIFACT, not a service disruption

- Symptom: the runner reaches Wakefield-241 St at 10:08. The leg `2 | [201] | [224]` then boards at **+1 14:47**,
  so only 216/475 stations are covered.
- The 2 ran normally that day: 98 southbound 2 trips from Wakefield reached 135 St between 10:00 and 24:00, about 14 an hour,
  the same as Nov 5 (92).
- Cause: one corrupted trip in the Nov 7 file (the solver loads the next day too), `1794057210_2..N01R`.
  It is labelled direction 0 (northbound) and mixes 2-line and 1-line stops (…228, 137, 132, 128, 127, 217, 216, …)
  with impossible times: Wakefield [201] at 38:47:30, then Central Park North [227] 2 min later.
  PLAN mode settles a leg's direction by trying direction 0 first (`solver.go` main and `canon`). This one bad trip makes
  direction 0 "valid" for 201->224. The leg is then locked to that single trip, and normal southbound trains are
  rejected because they do not cover the bad trip's `canonical` stops (the Lenox stations) before 135 St.
- Proof: a copy of the day with only that trip removed (`swarm/s2-robust/nov06_fixed/`) replays to completion.
  Leader **28:45:34**, best variant 28:24:30.
  The day's real disruption is the overnight Lefferts shuttle GO (the shuttle boards at 05:04 against 03:59), which costs about 60 min.
- The same kind of artifact explains part of **11-24** (453/475, INCOMPLETE). A real Jerome 4 express GO (09:30-14:30)
  combines with one 4 trip mislabelled as dir 0 (`1795538730_4..S03R`, 16:45). The runner waits at Woodlawn 11:13 -> 16:45,
  but the locals had already resumed at about 14:30.
- Suggested tool fix, for whoever owns realday/solver: choose the leg direction by majority (or skip trips whose
  direction_id disagrees with the stop suffix N/S), or drop trips with time-travel or mixed-line stop sequences in
  build_day.py. With it, Nov 6 becomes a ~28:45 day for the leader. That does not change its 25th-percentile score, since the day is slower than the 25th-percentile day.

## Variants (scored with `ms.py`, which matches realscore exactly; winners confirmed with realday/realscore.py)

| variant | timetable | train p25 | train median | train best | test p25 / median / best |
|---|---|---|---|---|---|
| leader (T0 02:40) | 22:47:30 | 24:52:46 | 25:56:45 | 24:14:37 | 26:55:26 / 27:21:54 / 26:53:43 |
| **T0 02:58 (same legs) = best_real_242449** | 23:27:30 | **24:24:49** | **25:32:53** | **23:49:30** | **26:34:47 / 27:03:34 / 26:33:47** |
| T0 02:00 | not captured | 26:28:57 | 28:12:51 | 24:53:02 | |
| T0 02:20 | | 25:33:20 | 26:57:00 | 24:33:02 | |
| T0 02:50 | 23:27:30 | 24:37:27 | 25:39:44 | 23:49:30 | |
| T0 02:55 / 03:00 / 03:02 | 23:27:30 | 24:24:49 | 25:32:53 | 23:49:30 | (same plateau) |
| T0 03:04 / 03:06 / 03:10 | 23:07:30 | 24:59-25:08 | 27:51:57 | 23:49:30 | |
| T0 03:30-03:40 | | 24:48 | 30:25:50 | 23:43:01 | |
| FS moved to midday at Botanic Garden (`fsmid`) | **23:07:30** | 24:37:27 | 27:02:30 | **23:31:02** | 26:28:45 / 26:33:47 / 26:21:35 |
| evening Bay Ridge detour (`rbr1`) | 24:37:00 | 26:06:26 | 27:39:03 | 24:36:57 | 25:55:47 / 27:09:59 / 25:55:31 |


Why a later start wins: on real days the runner cannot reach Inwood much before the overnight A allows (about 05:35-06:20).
The leader's 02:42 departure is then partly dead time, and it also leans on a 1:49 walk margin for the 03:59 shuttle and a
2:30 transfer for the 04:13 A. Starting from Far Rockaway at ~03:02 aims at the 04:19 shuttle / 04:32 A. On most real days
the runner reaches Inwood at the same clock time, so each day loses ~20 min less of elapsed time.
On the timetable it costs 40 min (22:47:30 -> 23:27:30), because the night tail slips an hour, but real days are already ~2 h late there.
The 02:55-03:02 plateau is flat, so T0 02:58 sits in the middle of it, away from the cliff at 03:04.

`fsmid` has the better timetable time (23:07:30) and the better best day (23:31:02, and 26:21 on test). It loses on train p25 and median
because shifting the afternoon by a few minutes changes which late-evening Q it catches: on 11-02 that Q skips the Brighton local
stops, and the end-of-day sweep then takes ~2 h (27:02 against 24:20). It is a candidate if "best day" is weighted more heavily.

No variant gets a real day under 21:14:42. The best real day of any variant is 23:31:02.
