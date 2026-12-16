# Subway Challenge swarm brief

## UPDATE Dec 15 (read first)
- Runner pace is now **7 mph (3.13 m/s)**, the default in ./solver (user-confirmed).
- Real-day data was rebuilt (realday/build_day.py): missing interior stops and terminal arrivals are
  re-inserted from published stopping patterns, and trips duplicated across daily files are deduped
  (they used to create time-travelling "glued" trains that sent the solver into a memory-eating loop).
- ./solver PLAN mode now skips the GRASP warm-up, so realscore no longer times out (~0.5 s/day).
- REPLAN=1 (with optional REPLAN_DAYS=d1,d2,...) = runner who re-orders the remaining legs after
  falling more than REPLAN_LAG s (default 240) behind. Experimental and NOT safe yet: mixed results.
- **CPU/MEMORY RULE: the Mac crashed once. Never run more than 2 solver processes at once per agent,
  always `nice`, and never run REPLAN without a memory check.**
- Current real-day leader: swarm/rd1-upside/best_real_260138.txt: record score (25th pct, train)
  24:52:46, median 25:56:45, best day 24:14:37. Timetable best is still 22:43:00 (swarm/m1-bronx).


## Goal
Find a route through every NYC subway station that beats the Guinness record
**21:14:42** (Mohamed Abdelhamid / Percepta, Nov 17–18 2026), **as measured by
`verify.py`** against the real MTA weekday timetable. Aim for under **21:00:00** so
there is margin. Never claim a time that `verify.py` did not print.

## Rules (Guinness "Fastest time to travel to all New York City Subway stations")
- You must be aboard a train that **stops** at every station. Passing through on an
  express does NOT count. Boarding or alighting there counts.
- Between stations you may ride, walk/run, or use scheduled public transport (we
  model only subway + running). No taxis or bikes.
- Staten Island Railway is excluded. The timetable has 475 subway station IDs
  (the official count is 472; some complexes are split). We require all 475,
  which is stricter.
- Clock = first train departure → arrival at the last new station.

## Model assumptions (fixed; do not change them to "win")
- Same-station train change: 120 s. Running: 3.13 m/s (7 mph, user-confirmed Dec 15) × 1.3 street detour
  + 120 s to exit/enter stations. Runs up to ~5 km to the 40 nearest stations.
  Official in-complex transfers use the MTA minimum transfer times.
- Weekday timetable (fall 2026 pick), the previous night's late trains included,
  so a run can start after midnight and cross into the next day.

## Tools (all in /Users/arakelian/Desktop/garden/subway/)
- `python3 plan.py PLAN.txt` decodes a plan in about 2 seconds. It prints every
  ride and run with times, the number of new stations, the running count, and
  the list of MISSING stations. It writes PLAN.legs and PLAN.json.
- `python3 plan.py PLAN.txt --complete` greedily sweeps up anything you missed
  after your last leg. This is useful to see the true finish time; the sweep is
  usually bad, so fold the stations back into your plan by hand.
- `python3 verify.py PLAN.json` is the independent judge. It prints the elapsed
  time and checks every connection.
- `python3 svc.py "Station Name" HH:MM [minutes]` lists departures at that
  station: route, destination and next stops. Use it to see express/local
  patterns by hour. Station IDs work too: `svc.py "[D13]" 18:30`.
- Optional polish (CPU heavy; at most once or twice, and keep GOMAXPROCS=2):
  `GOMAXPROCS=2 ./solver -legs PLAN.legs -secs 60 -psecs 180 -out YOURDIR/polished.json`
  This anneals from your plan, then `verify.py YOURDIR/polished.json`.
- Station IDs/names: `gtfs/stops.txt` (location_type=1 rows). Names were updated
  in 2026; e.g. 149 St-Grand Concourse is now "149 St-Hostos" ([222] for 2/5,
  [415] for 4), and Jamaica Center is "Jamaica Center-York College".

## Plan format (PLAN.txt)
```
T0 01:30                       # earliest time you are at the first station
ROUTE | From station | To station
2 | [222] | Wakefield-241 St    # [ID] disambiguates
```
A leg = "get to From by the fastest way (the decoder routes you by train/run;
stations a train stops at on the way count), then ride a train of ROUTE (or any
other train that makes all the still-needed stops) from From to To." Route ids:
1 2 3 4 5 6 6X 7 7X A C E B D F FX M G J Z L N Q R W GS FS H.

## Timetable traps already found (verify with svc.py, don't assume)
- AM rush: Pelham Bay Park has only 6X (express south of Parkchester); locals start
  at Parkchester. Use `6X | Pelham Bay Park | Parkchester` then `6 | Parkchester | ...`.
- The D runs **express on the Concourse** in the peak direction; it skipped
  155/161/167/170/174-175/182-183 St at 18:36 northbound.
- The N is **not** local at 21:00 (29 stops Ditmars→Coney). From the **22:59**
  N at Astoria-Ditmars on, it makes **44 stops** to Coney Island (all-local:
  Astoria, Broadway local, 4 Av local, Sea Beach). This is Percepta's trick.
- Verified: in this feed the **M uses 63 St** (57 St [B10], Lexington Av/63,
  Roosevelt Island, 21 St-Queensbridge) and the **F uses 53 St** (5 Av/53,
  Lexington Av/53, Court Sq-23 St). The M from 6 Av runs Essex → Williamsburg →
  Myrtle → Middle Village.
- The F to "57 St" [B10] is rare; it waited hours. The Lefferts branch at night is a
  shuttle; running back from Lefferts to Rockaway Blvd was quicker.
- The overnight A runs local through Brooklyn and Manhattan: from Rockaway Blvd
  at 03:46 it reached Inwood at 05:15 and collected 48 new stations.

## What is known about record routes
- Starts: the Rockaways, Far Rockaway (Ahn, Jones) or Rockaway Park (Percepta),
  around 2–4 am. Ahn chose 2 am because doors open and close faster at night.
- Ends: Flushing-Main St (Ahn, Jones), or SW Brooklyn (Percepta: 9 Av on the D, 95 St
  on the R) after the late-night local N.
- Runs used: 241 St (2) → Dyre Av (5), 1.9 mi; Bay Ridge-95 St (R) → 8 Av (N),
  1.8 mi; 5 to Morris Park then over to Pelham Bay Park (the 'Mo took a bus' and 'Mo at 23:50' details are UNSOURCED — treat as unverified);
  J five stops out → run to Grant Av (A). Runners covered 14–19 miles on foot.
- Percepta went express (N/Q) on Broadway during the day and picked up the local
  stops on the late-night local N.

## STRONGEST BASE: Percepta's own published route (from their stack page data)
swarm/mo/best475_t0200.txt -> 23:03:00 verified in OUR model (Percepta's model: 21:31:55
on 2026-05-26). Far Rockaway 02:00 start -> Astoria-Ditmars finish. Seed from it / best.py.
Our model is ~1:31 harsher on the identical route (at the old 6 mph; now 7 mph, plus our 120 s run overhead
vs their ~7 mph), so beating 21:14:42 here needs a genuinely better ROUTE.

## Reference attempt (v2.txt, 21:43 elapsed for 398/475; full sweep = 31:57)
v2 covered everything by 23:23 except: the 7 line (forgotten), Lower Manhattan
2/3/4/5 and R stops, Eastern Pkwy local (Bergen, Grand Army Plaza, Brooklyn
Museum, Hoyt, Clark, Borough Hall, Park Pl), the Concourse (express at 18:36), the
F's Jamaica branch, the F's E. Broadway, Delancey, York and 2 Av, the 53 St
stations, the 4 Av local, Franklin shuttle, 138 St-GC, GS/Times Sq/GC 7,
World Trade Center, Grand St and 7 Av (B/D).
Copy v2.txt into your own folder as a starting point if useful.

## House rules for swarm agents
- Work ONLY inside your own folder `swarm/<your-name>/`. Do not edit solver.go,
  plan.py, verify.py, svc.py, gtfs/, or other agents' folders.
- Never edit the model assumptions. Never fabricate a time; report verify.py output.

## Real-day replays (recorded MTA train movements, not the timetable)
- realday/YYYY-MM-DD/ holds what trains ACTUALLY did that day (from subwaydata.nyc, built
  from the MTA realtime feed). Build a day: `python3 realday/build_day.py 2026-12-10`.
- Decode a plan on a real day: `GTFS_DIR=realday/2026-12-10 NOCOPY=1 PLAN=1 COMPLETE=1
  GOMAXPROCS=2 ./solver -legs plan.legs` (plan.py writes the .legs). verify.py also honours GTFS_DIR.
- Replay a plan across many weekdays: `python3 realday/replay.py plan.legs 2026-11-02 2026-12-11`.
- The scheduled-timetable score (verify.py with no GTFS_DIR) is still the leaderboard score.
