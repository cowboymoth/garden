# Real-day failure analysis (rd1-diagnose)

Champion analysed: swarm/m1-bronx/best_224300.txt (22:43:00 timetable). All numbers below come from
replays of real recorded days (realday/<date>), mostly the 23 TRAIN days. Tools live in
swarm/rd1-diagnose/tools/ (read-only use is fine, copy them to your folder if you want to change them).

## 0. TOOL ARTIFACTS: read these first

### 0a. 4 of realscore's 5 champion "FAILs" are timeouts, not plan failures
`solver` runs a plan-independent GRASP warm-up (40 random greedy runs) BEFORE it decodes your legs in
PLAN mode. On 2026-11-18, 11-19, 11-30 and 12-01 that warm-up alone takes over 30 s, so realscore's 30 s
timeout kills it and prints FAILED **for every plan**. The champion actually finishes those days in
30:08, 28:42, 36:00 and 30:09.
- Consequence: under realscore, **no plan can score better than 19/23 train days**. Those 4 days always
  sort to the top as FAIL. That doesn't move the 25th percentile (the 6th-best day) unless a plan has
  18 or more real failures.
- Fast exact replica: `swarm/rd1-diagnose/tools/fsolver` is solver.go with the warm-up skipped in
  PLAN mode. It gives byte-identical timelines (checked) in about 0.5 s per day.
  `python3 swarm/rd1-diagnose/tools/fscore.py PLAN.txt train [outdir]` scores all 23 days in about
  4 s and saves every day's timeline. It is not the official score, so confirm with realscore.py.

### 0b. Replay semantics that cost you stations (solver execLeg)
- A leg boards the FIRST train of that ROUTE+direction from From that reaches To (findTrip). It does
  **not** check that the train makes the needed stops. A different-route train is only used if it
  arrives earlier AND covers every needed stop. So a skip-stop or express train of the same route id
  gets boarded, and the skipped stations go to the end-of-day sweep.
- The leg's To station must appear in the train's recorded stop list. Terminal arrivals are often
  missing from the feed: midday northbound 1 trains are recorded only to 238 St [103], not
  Van Cortlandt [101]; late-night 6 trains often only to Canal [639], not Brooklyn Bridge [640].
  **End legs one stop short of a terminal when you can.** Boarding a train AT the terminal is fine.
- Direction hijack: PLAN mode tries direction 0 first. A mislabelled dir-0 trip that happens to
  contain From before To becomes the leg's "canonical" stop set. Usually harmless, but on 11-11 and
  11-12 `A | [A02] | [A09]` picked up a garbled trip and the replay waited until 23:46 for it, a loss
  of 11 to 35 hours. `tools/hijack.py plan.legs` lists the risky legs per day.
- A leg whose canonical stations are all already visited is SKIPPED at zero cost. So you can add
  **backup legs** that only fire on days when an earlier leg missed stations.
- Random gaps: the feed drops individual stop records. About half of all L trips are missing one of
  L16/L20/L21/L22, for example. Every gap becomes a sweep item, and the end-of-day sweep at 3 to 6 am
  costs 1 to 3 hours for 2 to 6 stations.

## 1. Planned service changes (GOs) found in the real data, by line

| What | Days affected (train) | Test days | Effect on champion |
|---|---|---|---|
| Lexington Av south of Grand Central: no trains about 22:00-05:00 | Mon-Thu nights 11-02..05, 11-09..12 | none | `6 PBP->Bklyn Bridge` waits until about 04:20 |
| 6 at night runs only Pelham Bay->125 St, skips 614-618 | early hours of 11-30, 12-01, 12-02, 12-03 (about 00:30-04:40) | none | same leg waits until about 04:40 |
| 6 at night express in Manhattan 125->86->59->GC (skips 116..68, 51) | 11-13, 11-20 (Friday nights) | ? | 6 local stops swept at the end |
| Manhattan-bound J skips Chauncey/Halsey/Gates/Kosciuszko (J28-J31) about 09:30-15:00 | 14/23 (11-03,04,05,10,11,17,18,19,20,24,25, 12-02,03,04) | 3/5 | `J 121 St->Myrtle` boarded after about 09:30 misses 4 stations. Jamaica-bound J still stops there middays. |
| Lefferts shuttle not running 02:00-05:00 | 11-03..06, 11-16 | none | `A Lefferts->Euclid` waits until about 05:00 (+60 min) |
| Lefferts branch (A63/A64/A65) absent from feed all day | 11-09..13 (472-station days) | none | leg dropped (BAD LEG) |
| Overnight A not north of Jay St (A41) at all, 00-05 | 11-17..20 | none | `A Euclid->Chambers` waits until about 05:00 (+40-50) |
| Overnight A via F in Manhattan (Jay->York->E Bway->2 Av->B'way-Laf->W4) | early 11-02, 11-16, 11-23 | none | same leg waits until about 04:55 |
| H shuttle: NO overnight trips recorded | 11-23, 11-30 (first H15 departure 05:10) | none | +130 min at the start |
| H shuttle otherwise every about 20 min overnight (02:40, 03:00, 03:20, 03:40, 04:00, 04:20, 04:45, 05:10 from H15) | all other days | all | missing the 03:00 costs about 20 min, not 60 |
| Midday 1 trains recorded to 238 St only (101 missing) about 11:00-14:15 | most days | most | `1 South Ferry->242` waited up to 2.5 h. Fix: end at [103]. |

**The 5 TEST days (Dec 7-11) are "clean":** normal overnight A, Lefferts and Lex. Only the J midday
skip shows up there (3/5). November is full of overnight GOs. Don't over-fit to them.

## 2. Where the champion loses time (per-leg lateness vs timetable)
Per-leg table: swarm/rd1-diagnose/v1_delay.txt (minutes late at the end of each leg, per day).
- On "good" days, lateness is about +50-60 min by 08:00 (missed 03:00 H, A overnight GOs). It then
  creeps by about 1 min per leg (tight timetable transfers that slip one headway) to about +100-150 by 22:00.
- `6 Pelham Bay->Brooklyn Bridge` (timetable 22:12) is the biggest single killer: +25 to +280 min on
  15/23 days, from the Lex GOs plus 20-min late-night headways.
- After the last leg (about 03:30-08:30 real), the sweep of 2-16 missed stations takes 1.5-3.5 h.
- Champion median of plan-only end time: about 05:30 next day. Best day 27:02.

## 3. Most-missed stations without the sweep (tools/miss.py, champion+1-fix)
- J28-J31 (J GO above): 14/23 days
- L21 / L15 / L16 / L20 / L22 (random feed gaps on the L): 14/23 days
- Pelham line + Lex local (6 GOs): 6/23
- 721 Vernon Blvd (canonical noon 7 trip lacks it, so a 7X satisfies the leg): 6/23

## 4. Fixes tried (fast replay, 23 train days; official realscore when marked)
- F1 `1 | [142] | [101]` -> `[103]`: p25 29:29 -> 28:42, median 31:28 -> 30:17 (fast replay).
(more below as they are scored)
