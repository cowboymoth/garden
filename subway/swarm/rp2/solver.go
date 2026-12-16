// solver.go — search for a fast route through every NYC subway station.
//
// The record ("Fastest time to travel to all New York City Subway stations",
// Guinness) requires being aboard a train that STOPS at every station. Passing
// through on an express does not count. Between stations you may ride, walk or
// run, or take scheduled public transport. No taxis or bikes. The clock runs
// from the first train out of the start station to the arrival at the last
// new station.
//
// What this program does, in plain terms:
//  1. Loads the official MTA weekday timetable (GTFS = the standard file
//     format transit agencies publish schedules in).
//  2. Builds every scheduled train movement ("connection": train T leaves
//     station A at 10:03 and reaches station B at 10:05) over two days, so a
//     run can cross midnight.
//  3. A route is a list of "legs": "ride route R in direction d from station
//     X to station Y." Between legs, the program finds the fastest way (by
//     train or on foot) to the next leg's start. This uses the Connection
//     Scan Algorithm, a standard fastest-journey search over a timetable.
//  4. Builds starting routes with a randomized greedy rule: "next, do the
//     ride that collects the most new stations per minute."
//  5. Improves them with simulated annealing: try a random edit (swap two
//     legs, reverse a block, change where a leg ends...), keep it if it is
//     faster, and sometimes keep a slower one early on so the search can
//     escape dead ends.
//
// Usage: go run solver.go [-secs 300] [-chg 120] [-mps 2.7] [-out plan.json]
package main

import (
	"encoding/csv"
	"encoding/json"
	"flag"
	"fmt"
	"io"
	"math"
	"math/rand"
	"os"
	"runtime"
	"sort"
	"strconv"
	"strings"
	"sync"
	"time"
)

// GTFS folder; GTFS_DIR env overrides it (e.g. a recorded real day from realday/)
var GTFS = func() string {
	if d := os.Getenv("GTFS_DIR"); d != "" {
		return strings.TrimRight(d, "/") + "/"
	}
	return "/Users/arakelian/Desktop/garden/subway/gtfs/"
}()
const INF = int32(1 << 30)
const DAY = 86400

// Tunable assumptions (flags). Defaults are deliberately a bit conservative.
var (
	CHG       int32   = 120    // seconds to change trains inside one station
	RUN_MPS   float64 = 3.13   // running pace between stations, m/s (7 mph; user-confirmed runner pace)
	DETOUR    float64 = 1.3    // street distance / straight-line distance
	WALK_OH   int32   = 60     // seconds to exit one station and enter another (fit to Percepta's 47 published runs: 57 s + crow/2.48 m/s)
	MAX_WALKM float64 = 5000.0 // longest run between stations we allow, meters (~3.1 mi)
)

type Station struct {
	ID, Name string
	Lat, Lon float64
}
type Trip struct {
	Route  int16
	Dir    int8
	ID     string
	Off    int32 // 0 = day 1, 86400 = same timetable on day 2
	Stops  []int32
	Arr    []int32
	Dep    []int32
}
type Conn struct {
	Dep, Arr int32
	From, To int32
	Trip     int32
	Seq      int16 // position of From inside the trip
}
type Foot struct{ To, Dur int32 }
type DepEv struct {
	Dep  int32
	Trip int32
	Pos  int16
}

var (
	stations []Station
	stIdx    = map[string]int32{}
	N        int
	routes   []string
	routeIdx = map[string]int16{}
	trips    []Trip
	conns    []Conn
	foot     [][]Foot
	footM    [][]float64 // meters, parallel to foot
	depsByK  [][]DepEv   // key = ((route*2+dir)*N + station)
	keysAt   [][]int32   // keys that depart from each station
)

// A "world" is one set of train movements: the published timetable, or a recorded real day.
// REPLAN mode loads both: the runner executes on the real day but re-plans on the timetable.
type World struct {
	trips   []Trip
	conns   []Conn
	depsByK [][]DepEv
	keysAt  [][]int32
	canon   map[Leg]Canon // leg -> typical stations, computed in THIS world
	foot    [][]Foot      // footpaths among the stations THIS world serves (see load)
	footM   [][]float64
	pre     Bits          // stations with no service at all in this world (count as done)
	name    string
}

var wMain, wStatic *World // wStatic only in REPLAN mode (first forecast world)
var foreNames []string
var wFore []*World        // forecast worlds: the timetable, or several OTHER recorded days (REPLAN_DAYS)
const STATIC_DIR = "/Users/arakelian/Desktop/garden/subway/gtfs/"

var curW *World

func use(w *World) {
	trips, conns, depsByK, keysAt, curW = w.trips, w.conns, w.depsByK, w.keysAt, w
	foot, footM = w.foot, w.footM
}

var preVis Bits // stations counted as done at the start (not served at all on the replayed real day)

// ---------- bitset of visited stations ----------
type Bits [8]uint64

func (b *Bits) Has(i int32) bool { return b[i>>6]&(1<<(uint(i)&63)) != 0 }
func (b *Bits) Set(i int32)      { b[i>>6] |= 1 << (uint(i) & 63) }
func (b *Bits) SubsetOf(o *Bits) bool {
	for i := range b {
		if b[i]&^o[i] != 0 {
			return false
		}
	}
	return true
}

// ---------- loading ----------
func readCSV(name string, fn func(h map[string]int, row []string)) { readCSVAt(GTFS, name, fn) }

func readCSVAt(dir, name string, fn func(h map[string]int, row []string)) {
	f, err := os.Open(dir + name)
	if err != nil {
		panic(err)
	}
	defer f.Close()
	r := csv.NewReader(f)
	r.ReuseRecord = true
	hdr, _ := r.Read()
	h := map[string]int{}
	for i, c := range hdr {
		h[strings.TrimPrefix(c, "\ufeff")] = i
	}
	for {
		row, err := r.Read()
		if err == io.EOF {
			break
		}
		if err != nil {
			panic(err)
		}
		fn(h, row)
	}
}

func hms(s string) int32 {
	p := strings.Split(s, ":")
	a, _ := strconv.Atoi(p[0])
	b, _ := strconv.Atoi(p[1])
	c, _ := strconv.Atoi(p[2])
	return int32(a*3600 + b*60 + c)
}

func haversine(a, b Station) float64 {
	const R = 6371000.0
	la1, la2 := a.Lat*math.Pi/180, b.Lat*math.Pi/180
	dla, dlo := la2-la1, (b.Lon-a.Lon)*math.Pi/180
	h := math.Sin(dla/2)*math.Sin(dla/2) + math.Cos(la1)*math.Cos(la2)*math.Sin(dlo/2)*math.Sin(dlo/2)
	return 2 * R * math.Asin(math.Sqrt(h))
}

// GTFS lists these single stations twice (separate levels/lines); the official 472-station count treats each as one.
var stAlias = map[string]string{"D13": "A12", "D20": "A32", "718": "R09"}

func load() {
	parent := map[string]string{}
	info := map[string]Station{}
	readCSV("stops.txt", func(h map[string]int, r []string) {
		id, p := r[h["stop_id"]], r[h["parent_station"]]
		if p == "" {
			p = id
		}
		if a, ok := stAlias[p]; ok && os.Getenv("STATIONS475") == "" {
			p = a // one physical station listed twice in GTFS (two levels): count it once, as the official 472 does
		}
		parent[id] = p
		if r[h["location_type"]] == "1" {
			la, _ := strconv.ParseFloat(r[h["stop_lat"]], 64)
			lo, _ := strconv.ParseFloat(r[h["stop_lon"]], 64)
			info[id] = Station{id, r[h["stop_name"]], la, lo}
		}
	})
	type rawTrip struct {
		route string
		dir   int8
	}
	type st struct {
		seq      int
		stop     string
		arr, dep int32
	}
	readTrips := func(dir string) (map[string]rawTrip, map[string][]st) {
		tinfo := map[string]rawTrip{}
		readCSVAt(dir, "trips.txt", func(h map[string]int, r []string) {
			if r[h["service_id"]] != "Weekday" || r[h["route_id"]] == "SI" {
				return // weekday only; Staten Island Railway is not part of the challenge
			}
			d, _ := strconv.Atoi(r[h["direction_id"]])
			tinfo[r[h["trip_id"]]] = rawTrip{r[h["route_id"]], int8(d)}
		})
		tst := map[string][]st{}
		readCSVAt(dir, "stop_times.txt", func(h map[string]int, r []string) {
			id := r[h["trip_id"]]
			if _, ok := tinfo[id]; !ok {
				return
			}
			sq, _ := strconv.Atoi(r[h["stop_sequence"]])
			tst[id] = append(tst[id], st{sq, parent[r[h["stop_id"]]], hms(r[h["arrival_time"]]), hms(r[h["departure_time"]])})
		})
		return tinfo, tst
	}
	replan := os.Getenv("REPLAN") != "" || os.Getenv("LIVE") != "" // LIVE also needs the published timetable
	tinfoM, tstM := readTrips(GTFS)
	type rawSet struct {
		tinfo map[string]rawTrip
		tst   map[string][]st
		offs  []int32
	}
	var fore []rawSet
	rsaDays := os.Getenv("RSA_DAYS")
	if os.Getenv("LIVE") != "" {
		// LIVE: world 1 = the published timetable (stop patterns, segment run times, fallback future);
		// worlds 2.. = OTHER recorded days used as "typical behaviour" beyond the live horizon.
		// The replayed day itself is always removed from the pool, so it never forecasts itself.
		ti, ts := readTrips(STATIC_DIR)
		fore = append(fore, rawSet{ti, ts, []int32{-DAY, 0, DAY}})
		foreNames = append(foreNames, "timetable")
		me := strings.TrimRight(GTFS, "/")
		me = me[strings.LastIndex(me, "/")+1:]
		var cand []string
		if pool := os.Getenv("LIVE_POOL"); pool != "" {
			if b, err := os.ReadFile(pool); err == nil { // a days file (one date per line, # comments)
				pool = string(b)
			}
			for _, d := range strings.FieldsFunc(pool, func(r rune) bool { return r == ',' || r == '\n' }) {
				if d = strings.TrimSpace(d); d != "" && d != me && !strings.HasPrefix(d, "#") {
					cand = append(cand, d)
				}
			}
		}
		k := envInt("LIVE_K", 4)
		base := "/Users/arakelian/Desktop/garden/subway/realday"
		for i := 0; i < k && len(cand) > 0; i++ {
			d := cand[i*len(cand)/k]
			if d == me {
				panic("live pool contains the replayed day")
			}
			ti, ts := readTrips(base + "/" + d + "/")
			fore = append(fore, rawSet{ti, ts, []int32{0}})
			foreNames = append(foreNames, d)
		}
		livePoolN = len(fore) - 1
		// LIVE_TESTS: the days to replay, all in this one process (worlds after the pool)
		for _, d := range strings.Split(os.Getenv("LIVE_TESTS"), ",") {
			if d = strings.TrimSpace(d); d == "" {
				continue
			}
			for _, p := range foreNames[1:] {
				if p == d {
					panic("test day " + d + " is also in the forecast pool")
				}
			}
			ti, ts := readTrips(base + "/" + d + "/")
			fore = append(fore, rawSet{ti, ts, []int32{0}})
			foreNames = append(foreNames, d)
		}
	} else if replan || rsaDays != "" {
		days := os.Getenv("REPLAN_DAYS")
		if pool := os.Getenv("REPLAN_POOL"); pool != "" && days == "" {
			me := strings.TrimRight(GTFS, "/")
			me = me[strings.LastIndex(me, "/")+1:]
			var cand []string
			for _, d := range strings.Split(pool, ",") {
				if d = strings.TrimSpace(d); d != "" && d != me {
					cand = append(cand, d)
				}
			}
			k := envInt("REPLAN_K", 4)
			var pick []string
			for i := 0; i < k && len(cand) > 0; i++ {
				pick = append(pick, cand[i*len(cand)/k])
			}
			days = strings.Join(pick, ",")
			os.Setenv("REPLAN_DAYS", days)
		}
		if rsaDays != "" {
			days = rsaDays
		}
		if days != "" {
			base := strings.TrimRight(os.Getenv("REALDAY_ROOT"), "/")
			if base == "" {
				base = "/Users/arakelian/Desktop/garden/subway/realday"
			}
			for _, d := range strings.Split(days, ",") {
				ti, ts := readTrips(base + "/" + strings.TrimSpace(d) + "/")
				fore = append(fore, rawSet{ti, ts, []int32{0}})
				foreNames = append(foreNames, strings.TrimSpace(d))
			}
		} else {
			ti, ts := readTrips(STATIC_DIR)
			fore = append(fore, rawSet{ti, ts, []int32{-DAY, 0, DAY}})
		}
	}
	// stations = parents served by at least one weekday subway trip (in either world)
	ids := []string{}
	seen := map[string]bool{}
	servedM := map[string]bool{}
	for _, v := range tstM {
		for _, s := range v {
			servedM[s.stop] = true
			if !seen[s.stop] {
				seen[s.stop] = true
				ids = append(ids, s.stop)
			}
		}
	}
	for _, f := range fore {
		for _, v := range f.tst {
			for _, s := range v {
				if !seen[s.stop] {
					seen[s.stop] = true
					ids = append(ids, s.stop)
				}
			}
		}
	}
	sort.Strings(ids)
	for _, id := range ids {
		stIdx[id] = int32(len(stations))
		stations = append(stations, info[id])
	}
	N = len(stations)
	if os.Getenv("STATIONS475") == "" {
		for a, b := range stAlias {
			if i, ok := stIdx[b]; ok {
				stIdx[a] = i // route files may still name the merged ID
			}
		}
	}
	for _, id := range ids {
		if !servedM[id] {
			preVis.Set(stIdx[id])
		}
	}
	build := func(tinfo map[string]rawTrip, tst map[string][]st, offs []int32) *World {
		w := &World{canon: map[Leg]Canon{}}
		tids := make([]string, 0, len(tst))
		for id := range tst {
			tids = append(tids, id)
		}
		sort.Strings(tids)
		for _, off := range offs {
			for _, id := range tids {
				v := tst[id]
				sort.Slice(v, func(a, b int) bool { return v[a].seq < v[b].seq })
				ri, ok := routeIdx[tinfo[id].route]
				if !ok {
					ri = int16(len(routes))
					routeIdx[tinfo[id].route] = ri
					routes = append(routes, tinfo[id].route)
				}
				t := Trip{Route: ri, Dir: tinfo[id].dir, ID: id, Off: off}
				if off < 0 && v[len(v)-1].arr+off < 0 {
					continue // trip finished before midnight of day 1
				}
				for _, s := range v {
					if s.dep+off < 0 {
						continue
					}
					t.Stops = append(t.Stops, stIdx[s.stop])
					t.Arr = append(t.Arr, s.arr+off)
					t.Dep = append(t.Dep, s.dep+off)
				}
				if len(t.Stops) >= 2 {
					w.trips = append(w.trips, t)
				}
			}
		}
		for ti, t := range w.trips {
			for i := 0; i+1 < len(t.Stops); i++ {
				w.conns = append(w.conns, Conn{t.Dep[i], t.Arr[i+1], t.Stops[i], t.Stops[i+1], int32(ti), int16(i)})
			}
		}
		sort.Slice(w.conns, func(a, b int) bool {
			if w.conns[a].Dep != w.conns[b].Dep {
				return w.conns[a].Dep < w.conns[b].Dep
			}
			return w.conns[a].Arr < w.conns[b].Arr
		})
		return w
	}
	offsM := []int32{-DAY, 0, DAY}
	if os.Getenv("NOCOPY") != "" {
		offsM = []int32{0} // recorded day: times are already absolute, no day copies
	}
	wMain = build(tinfoM, tstM, offsM)
	for i, f := range fore {
		w := build(f.tinfo, f.tst, f.offs)
		if i < len(foreNames) {
			w.name = foreNames[i]
		}
		wFore = append(wFore, w)
	}
	if len(wFore) > 0 {
		wStatic = wFore[0]
	}
	// departures index (built after all routes are known, so both worlds share key numbering)
	index := func(w *World) {
		nk := len(routes) * 2 * N
		w.depsByK = make([][]DepEv, nk)
		for ti, t := range w.trips {
			for i := 0; i+1 < len(t.Stops); i++ {
				k := (int(t.Route)*2+int(t.Dir))*N + int(t.Stops[i])
				w.depsByK[k] = append(w.depsByK[k], DepEv{t.Dep[i], int32(ti), int16(i)})
			}
		}
		w.keysAt = make([][]int32, N)
		for k := range w.depsByK {
			if len(w.depsByK[k]) > 0 {
				d := w.depsByK[k]
				sort.Slice(d, func(a, b int) bool { return d[a].Dep < d[b].Dep })
				w.keysAt[k%N] = append(w.keysAt[k%N], int32(k))
			}
		}
	}
	index(wMain)
	for _, w := range wFore {
		index(w)
	}
	for _, w := range append([]*World{wMain}, wFore...) {
		var served Bits
		for _, t := range w.trips {
			for _, x := range t.Stops {
				served.Set(x)
			}
		}
		for i := int32(0); i < int32(N); i++ {
			if !served.Has(i) {
				w.pre.Set(i)
			}
		}
	}
	// footpaths: official in-complex transfers, plus running on the street.
	// Built PER WORLD over only the stations that world serves. A single shared list built over the
	// union of all loaded stations made a day's footpaths depend on which OTHER worlds were loaded:
	// a station closed on that day still took one of the "40 nearest" slots and could push out a
	// real run, so RSA and a standalone PLAN decode of the same day could differ.
	given := map[[2]int32]int32{}
	readCSV("transfers.txt", func(h map[string]int, r []string) {
		a, ok1 := stIdx[parent[r[h["from_stop_id"]]]]
		b, ok2 := stIdx[parent[r[h["to_stop_id"]]]]
		if !ok1 || !ok2 || a == b {
			return
		}
		m, _ := strconv.Atoi(r[h["min_transfer_time"]])
		given[[2]int32{a, b}] = int32(m)
	})
	// optional measured walk times (e.g. Percepta's street-routed runs): "FROMID|TOID" -> seconds, used instead of the formula
	walkOvr := map[[2]int32]int32{}
	if f := os.Getenv("WALK_OVR"); f != "" {
		var m map[string]int32
		if b, err := os.ReadFile(f); err == nil && json.Unmarshal(b, &m) == nil {
			for k, v := range m {
				ab := strings.SplitN(k, "|", 2)
				if len(ab) == 2 {
					if i, ok := stIdx[ab[0]]; ok {
						if j, ok := stIdx[ab[1]]; ok {
							walkOvr[[2]int32{int32(i), int32(j)}] = v
						}
					}
				}
			}
		}
		fmt.Printf("walk overrides: %d\n", len(walkOvr))
	}
	buildFoot := func(w *World) {
		w.foot = make([][]Foot, N)
		w.footM = make([][]float64, N)
		var srv []int // served stations, in station-ID order (stable tie-breaking whatever else is loaded)
		for i := 0; i < N; i++ {
			if !w.pre.Has(int32(i)) {
				srv = append(srv, i)
			}
		}
		for _, a := range srv {
			order := append([]int(nil), srv...)
			sort.SliceStable(order, func(x, y int) bool {
				return haversine(stations[a], stations[order[x]]) < haversine(stations[a], stations[order[y]])
			})
			for rank, b := range order {
				if rank > 40 {
					if _, ok := given[[2]int32{int32(a), int32(b)}]; !ok {
						continue
					}
				}
				if a == b {
					continue
				}
				d := haversine(stations[a], stations[b])
				g, ok := given[[2]int32{int32(a), int32(b)}]
				if ok {
					// official in-complex transfer: MTA minimums (mostly 180-300 s) are far above measured
					// times (Percepta's in-complex walks took 64-107 s); use our walking formula, capped by the official value
					if f := WALK_OH + int32(d*DETOUR/RUN_MPS); f < g && os.Getenv("MTA_XFER") == "" {
						g = f
					}
					w.foot[a] = append(w.foot[a], Foot{int32(b), g})
					w.footM[a] = append(w.footM[a], d)
				} else if v, ok := walkOvr[[2]int32{int32(a), int32(b)}]; ok {
					w.foot[a] = append(w.foot[a], Foot{int32(b), v})
					w.footM[a] = append(w.footM[a], d)
				} else if d <= MAX_WALKM {
					w.foot[a] = append(w.foot[a], Foot{int32(b), WALK_OH + int32(d*DETOUR/RUN_MPS)})
					w.footM[a] = append(w.footM[a], d)
				}
			}
		}
	}
	for _, w := range append([]*World{wMain}, wFore...) {
		buildFoot(w)
	}
	use(wMain)
}

// ---------- Connection Scan (fastest journeys over the timetable) ----------
type Par struct {
	Kind       int8 // 0 none, 1 start, 2 trip, 3 walk
	Trip       int32
	BPos, APos int16
	From       int32
}
type CSA struct {
	ep               int32
	stEp             []int32
	arr, brd         []int32
	arrPar, brdPar   []Par
	trEp             []int32
	trOn             []int16
}

func maxTrips() int {
	n := len(trips)
	if liveOn && wStatic != nil {
		m := len(wMain.trips) // merged live world = runner-day trips, then the future world's trips
		for _, w := range wFore {
			if len(w.trips) > m {
				m = len(w.trips)
			}
		}
		return 2 * m // any loaded day may be the runner's day
	}
	for _, w := range wFore {
		if len(w.trips) > n {
			n = len(w.trips)
		}
	}
	return n
}

func newCSA() *CSA {
	return &CSA{stEp: make([]int32, N), arr: make([]int32, N), brd: make([]int32, N),
		arrPar: make([]Par, N), brdPar: make([]Par, N), trEp: make([]int32, maxTrips()), trOn: make([]int16, maxTrips())}
}
func (c *CSA) touch(s int32) {
	if c.stEp[s] != c.ep {
		c.stEp[s] = c.ep
		c.arr[s], c.brd[s] = INF, INF
		c.arrPar[s], c.brdPar[s] = Par{}, Par{}
	}
}
func (c *CSA) Arr(s int32) int32 {
	if c.stEp[s] != c.ep {
		return INF
	}
	return c.arr[s]
}
func (c *CSA) Brd(s int32) int32 {
	if c.stEp[s] != c.ep {
		return INF
	}
	return c.brd[s]
}

// arr = time you arrive at a station; brd = earliest you can board a train there.
type State struct {
	S        int32
	A, B     int32
	LT       int32 // trip you are currently on (-1 if none)
	LTPos    int16
	Vis      Bits
	NVis     int
	FirstDep int32
	Finish   int32
	WalkM    float64
}

func (c *CSA) run(st *State, target int32, horizon int32) { c.runT(st, target, horizon, false) }

// byTrain: target counts only when a train stops there with you aboard.
func (c *CSA) runT(st *State, target int32, horizon int32, byTrain bool) {
	c.ep++
	s0 := st.S
	c.touch(s0)
	c.arr[s0], c.brd[s0] = st.A, st.B
	c.arrPar[s0], c.brdPar[s0] = Par{Kind: 1}, Par{Kind: 1}
	for _, f := range foot[s0] {
		c.touch(f.To)
		if st.A+f.Dur < c.brd[f.To] {
			c.brd[f.To] = st.A + f.Dur
			c.brdPar[f.To] = Par{Kind: 3, From: s0}
		}
	}
	if st.LT >= 0 {
		c.trEp[st.LT] = c.ep
		c.trOn[st.LT] = st.LTPos
	}
	i := sort.Search(len(conns), func(i int) bool { return conns[i].Dep >= st.A })
	for ; i < len(conns); i++ {
		cn := &conns[i]
		if cn.Dep > horizon || (target >= 0 && ((!byTrain && cn.Dep >= c.Brd(target)) || (byTrain && cn.Dep >= c.Arr(target)))) {
			break
		}
		on := c.trEp[cn.Trip] == c.ep
		if !on && c.Brd(cn.From) <= cn.Dep {
			c.trEp[cn.Trip] = c.ep
			c.trOn[cn.Trip] = cn.Seq
			on = true
		}
		if !on {
			continue
		}
		c.touch(cn.To)
		if cn.Arr < c.arr[cn.To] {
			c.arr[cn.To] = cn.Arr
			p := Par{Kind: 2, Trip: cn.Trip, BPos: c.trOn[cn.Trip], APos: cn.Seq + 1}
			c.arrPar[cn.To] = p
			if cn.Arr+CHG < c.brd[cn.To] {
				c.brd[cn.To] = cn.Arr + CHG
				c.brdPar[cn.To] = p
			}
			for _, f := range foot[cn.To] {
				c.touch(f.To)
				if cn.Arr+f.Dur < c.brd[f.To] {
					c.brd[f.To] = cn.Arr + f.Dur
					c.brdPar[f.To] = Par{Kind: 3, From: cn.To}
				}
			}
		}
	}
}

// Action = one step of the final plan (a ride or a walk), for printing.
type Action struct {
	Kind       string // "ride" or "walk"
	Trip       int32
	BPos, APos int16
	From, To   int32
	T0, T1     int32
	New        int
	Meters     float64
}

// reconstruct the journey to `target` (boardable there) from the last run().
func (c *CSA) path(target int32) []Action { return c.pathT(target, true) }

var pathLoops int // journeys whose back-trace looped (bad data); the leg is treated as failed

func (c *CSA) pathT(target int32, useBrd bool) []Action {
	var out []Action
	cur := target
	for {
		if len(out) > 4*N { // a real journey never has this many steps: the parent chain loops
			if pathLoops < 3 && os.Getenv("DEBUG_LOOP") != "" {
				for k := 0; k < 8 && k < len(out); k++ {
					a := out[k]
					fmt.Fprintf(os.Stderr, "loop %s %s->%s %d-%d trip %d\n", a.Kind, stations[a.From].ID, stations[a.To].ID, a.T0, a.T1, a.Trip)
				}
			}
			pathLoops++
			return nil
		}
		var p Par
		if useBrd {
			p = c.brdPar[cur]
		} else {
			p = c.arrPar[cur]
		}
		if p.Kind == 1 || p.Kind == 0 {
			break
		}
		if p.Kind == 2 {
			t := &trips[p.Trip]
			out = append(out, Action{Kind: "ride", Trip: p.Trip, BPos: p.BPos, APos: p.APos,
				From: t.Stops[p.BPos], To: t.Stops[p.APos], T0: t.Dep[p.BPos], T1: t.Arr[p.APos]})
			cur, useBrd = t.Stops[p.BPos], true
		} else {
			dur := c.brd[cur] - c.arr[p.From]
			m := haversine(stations[p.From], stations[cur])
			out = append(out, Action{Kind: "walk", From: p.From, To: cur, T0: c.arr[p.From], T1: c.brd[cur], Meters: m})
			cur, useBrd = p.From, false
			_ = dur
		}
	}
	for i, j := 0, len(out)-1; i < j; i, j = i+1, j-1 {
		out[i], out[j] = out[j], out[i]
	}
	return out
}

// apply a ride on trip ti from position p to q: every stop in between counts.
func (st *State) ride(ti int32, p, q int16, log *[]Action) {
	t := &trips[ti]
	if st.FirstDep == 0 {
		st.FirstDep = t.Dep[p]
	}
	nw := 0
	for k := p; k <= q; k++ {
		s := t.Stops[k]
		if !st.Vis.Has(s) {
			st.Vis.Set(s)
			st.NVis++
			nw++
			if st.NVis == N {
				tm := t.Arr[k]
				if k == p {
					tm = t.Dep[k]
				}
				st.Finish = tm
			}
		}
	}
	st.S = t.Stops[q]
	st.A = t.Arr[q]
	st.B = st.A + CHG
	st.LT, st.LTPos = ti, q
	if log != nil {
		*log = append(*log, Action{Kind: "ride", Trip: ti, BPos: p, APos: q, From: t.Stops[p], To: t.Stops[q], T0: t.Dep[p], T1: t.Arr[q], New: nw})
	}
}

func (st *State) applyPath(path []Action, log *[]Action) {
	for _, a := range path {
		if a.Kind == "ride" {
			st.ride(a.Trip, a.BPos, a.APos, log)
		} else {
			st.S, st.A, st.B, st.LT = a.To, a.T1, a.T1, -1
			st.WalkM += a.Meters * DETOUR
			if log != nil {
				*log = append(*log, a)
			}
		}
	}
}

// ---------- legs ----------
type Leg struct {
	Route    int16
	Dir      int8
	From, To int32
}
type Canon struct {
	OK   bool
	Trip int32
	P, Q int16
	Bits Bits
}

var atomicEvals int64
var noComplete bool

// FLEX=k env: adaptive leg order in plan decoding (see eval); 1 = rigid
var flexK = func() int { k, _ := strconv.Atoi(os.Getenv("FLEX")); if k < 1 { k = 1 }; return k }()
var canonMu sync.RWMutex
var canonCache = map[Leg]Canon{}

func findTrip(L Leg, after int32, maxTry int) (int32, int16, int16) {
	k := (int(L.Route)*2+int(L.Dir))*N + int(L.From)
	d := depsByK[k]
	i := sort.Search(len(d), func(i int) bool { return d[i].Dep >= after })
	for n := 0; i < len(d) && n < maxTry; i, n = i+1, n+1 {
		t := &trips[d[i].Trip]
		for q := d[i].Pos + 1; int(q) < len(t.Stops); q++ {
			if t.Stops[q] == L.To {
				return d[i].Trip, d[i].Pos, q
			}
		}
	}
	return -1, 0, 0
}

// the "typical" stations a leg covers (a midday trip), used to skip legs that
// would add nothing and to nudge leg endpoints.
func canon(L Leg) Canon {
	cache := canonCache
	if curW != nil {
		cache = curW.canon
	}
	canonMu.RLock()
	c, ok := cache[L]
	canonMu.RUnlock()
	if ok {
		return c
	}
	ti, p, q := findTrip(L, 12*3600, 400)
	if ti < 0 {
		ti, p, q = findTrip(L, 0, 100000)
	}
	c = Canon{OK: ti >= 0, Trip: ti, P: p, Q: q}
	if c.OK {
		for k := p; k <= q; k++ {
			c.Bits.Set(trips[ti].Stops[k])
		}
	}
	canonMu.Lock()
	cache[L] = c
	canonMu.Unlock()
	return c
}

func (c *CSA) execLeg(st *State, L Leg, log *[]Action, force bool) bool {
	cn := canon(L)
	if !cn.OK {
		return false
	}
	if !force && cn.Bits.SubsetOf(&st.Vis) {
		return true // nothing new here; skip
	}
	if st.S != L.From {
		c.run(st, L.From, st.A+4*3600)
		if c.Brd(L.From) >= INF {
			return false
		}
		pth := c.path(L.From)
		if pth == nil {
			return false // back-trace failed (looping data): skip this leg
		}
		st.applyPath(pth, log)
	}
	// stay on the same train if it is already going there
	if st.LT >= 0 {
		t := &trips[st.LT]
		if t.Route == L.Route && t.Dir == L.Dir && t.Stops[st.LTPos] == L.From {
			for q := st.LTPos + 1; int(q) < len(t.Stops); q++ {
				if t.Stops[q] == L.To {
					st.ride(st.LT, st.LTPos, q, log)
					return true
				}
			}
		}
	}
	b := st.B
	if st.FirstDep == 0 {
		b = st.A // very first boarding of the run: no transfer
	}
	ti, p, q := findTrip(L, b, 60)
	// any other train from L.From to L.To that still stops at every not-yet-
	// visited station on this stretch counts too; take whichever arrives first
	var need Bits
	for i := range need {
		need[i] = cn.Bits[i] &^ st.Vis[i]
	}
	bestArr := INF
	if ti >= 0 {
		bestArr = trips[ti].Arr[q]
	}
	for _, k := range keysAt[L.From] {
		d := depsByK[k]
		i := sort.Search(len(d), func(i int) bool { return d[i].Dep >= b })
		for n := 0; i < len(d) && n < 12 && d[i].Dep < bestArr; i, n = i+1, n+1 {
			t := &trips[d[i].Trip]
			var got Bits
			for qq := d[i].Pos; int(qq) < len(t.Stops); qq++ {
				got.Set(t.Stops[qq])
				if t.Arr[qq] >= bestArr {
					break
				}
				if t.Stops[qq] == L.To {
					if need.SubsetOf(&got) {
						ti, p, q, bestArr = d[i].Trip, d[i].Pos, qq, t.Arr[qq]
					}
					break
				}
			}
		}
	}
	if ti < 0 {
		return false
	}
	st.ride(ti, p, q, log)
	return true
}

// greedy: best ride by "new stations per minute", reaching its start by the
// fastest journey. lambda softens the ratio (adds fixed overhead seconds).
func (c *CSA) greedyStep(st *State, lambda float64, rng *rand.Rand, topK int) (Leg, bool) {
	c.run(st, -1, st.A+2*3600)
	type cand struct {
		score float64
		L     Leg
	}
	best := make([]cand, 0, topK+1)
	push := func(sc float64, L Leg) {
		if len(best) < topK || sc > best[len(best)-1].score {
			best = append(best, cand{sc, L})
			sort.Slice(best, func(a, b int) bool { return best[a].score > best[b].score })
			if len(best) > topK {
				best = best[:topK]
			}
		}
	}
	scan := func(ti int32, p int16) {
		t := &trips[ti]
		gain := 0
		var mark Bits
		for q := p; int(q) < len(t.Stops) && q < p+80; q++ {
			s := t.Stops[q]
			if !st.Vis.Has(s) && !mark.Has(s) {
				mark.Set(s)
				gain++
				if q > p {
					sc := float64(gain) / (float64(t.Arr[q]-st.A) + lambda)
					push(sc, Leg{t.Route, t.Dir, t.Stops[p], s})
				}
			}
		}
	}
	if st.LT >= 0 {
		scan(st.LT, st.LTPos)
	}
	for x := int32(0); x < int32(N); x++ {
		b := c.Brd(x)
		if b >= INF {
			continue
		}
		if st.FirstDep == 0 && x == st.S {
			b = st.A
		}
		for _, k := range keysAt[x] {
			d := depsByK[k]
			i := sort.Search(len(d), func(i int) bool { return d[i].Dep >= b })
			if i < len(d) {
				scan(d[i].Trip, d[i].Pos)
			}
		}
	}
	if len(best) == 0 {
		return Leg{}, false
	}
	pick := 0
	if rng != nil && len(best) > 1 {
		pick = rng.Intn(len(best))
	}
	return best[pick].L, true
}

// Evaluate a leg list: run it against the timetable, then greedily finish any
// stations it missed. Returns total time (seconds) and the executed legs.
func (c *CSA) eval(seq []Leg, t0 int32, lambda float64, log *[]Action) (int32, []Leg, State) {
	st := State{A: t0, B: t0, LT: -1, Vis: preVis}
	for i := int32(0); i < int32(N); i++ {
		if preVis.Has(i) {
			st.NVis++
		}
	}
	if len(seq) > 0 {
		st.S = seq[0].From
	}
	if liveOn && wStatic != nil && log != nil {
		return c.evalLive(st, seq, t0, lambda, log)
	}
	if wStatic != nil && log != nil {
		return c.evalReplan(st, seq, t0, lambda, log)
	}
	return c.evalFrom(st, seq, t0, lambda, log, nil)
}

// evalFrom runs legs in order from a given state, then greedy completion.
// times (optional) receives the clock after each leg (same length as seq).
func (c *CSA) evalFrom(st State, seq []Leg, t0 int32, lambda float64, log *[]Action, times *[]int32) (int32, []Leg, State) {
	var done []Leg
	if flexK > 1 {
		// FLEX policy (adaptive runner): look at the next flexK unfinished legs of the plan and
		// do whichever collects new stations fastest from where you are now (plan order is
		// favoured: each step further ahead must be ~10% better). k=1 is the rigid printed plan.
		pending := append([]Leg(nil), seq...)
		for len(pending) > 0 && st.NVis < N {
			bj, bsc := -1, -1.0
			for j := 0; j < flexK && j < len(pending); j++ {
				s2 := st
				if !c.execLeg(&s2, pending[j], nil, false) {
					continue
				}
				gain := s2.NVis - st.NVis
				if gain == 0 {
					continue
				}
				sc := float64(gain) / (float64(s2.A-st.A) + 600) * (1 - 0.1*float64(j))
				if sc > bsc {
					bj, bsc = j, sc
				}
			}
			if bj < 0 {
				pending = pending[1:]
				continue
			}
			L := pending[bj]
			pending = append(pending[:bj:bj], pending[bj+1:]...)
			before := st.NVis
			if c.execLeg(&st, L, log, false) && st.NVis > before {
				done = append(done, L)
			}
			if st.A > t0+40*3600 {
				return INF, done, st
			}
		}
	} else {
		for i, L := range seq {
			before := st.NVis
			if c.step(&st, seq, i, log) && st.NVis > before {
				done = append(done, L)
			}
			if times != nil {
				*times = append(*times, st.A)
			}
			if st.NVis == N {
				break
			}
			if st.A > t0+40*3600 {
				return INF, done, st
			}
		}
	}
	return c.complete(st, t0, lambda, log, done)
}

func (c *CSA) complete(st State, t0 int32, lambda float64, log *[]Action, done []Leg) (int32, []Leg, State) {
	for steps := 0; st.NVis < N && steps < 400 && !noComplete; steps++ {
		L, ok := c.greedyStep(&st, lambda, nil, 1)
		if !ok {
			return INF, done, st
		}
		before := st.NVis
		c.execLeg(&st, L, log, true)
		if st.NVis > before {
			done = append(done, L)
		}
		if st.A > t0+40*3600 {
			return INF, done, st
		}
	}
	if st.NVis < N {
		return INF, done, st
	}
	return st.Finish - st.FirstDep, done, st
}

// ---------- REPLAN: a runner who re-plans on the published timetable after a missed connection ----------
// The runner rides REAL trains (wMain = a recorded day). They know only the published timetable
// (wStatic). After each leg, if they are more than replanLag seconds behind what the timetable
// promised, they re-optimise the order of the remaining legs against the timetable from where
// they actually are (hill-climbing: move/swap/drop/flip legs), then carry on with real trains.
var replanLag = int32(envInt("REPLAN_LAG", 240))
var replanMs = envInt("REPLAN_MS", 1500)
var nReplans int

func envInt(k string, d int) int {
	if v, err := strconv.Atoi(os.Getenv(k)); err == nil {
		return v
	}
	return d
}

// static forecast of finishing the remaining legs from state st (runner's knowledge only)
var replanPad = int32(envInt("REPLAN_PAD", 120))

// forecast: mean finish time of the remaining legs from state st, over the forecast worlds
// (the published timetable, or several other recorded days = "how trains usually behave").
func (c *CSA) forecast(st State, seq []Leg, t0 int32, lambda float64, times *[]int32) int32 {
	pad := replanPad
	if os.Getenv("REPLAN_DAYS") != "" {
		pad = 0 // real variability is already in the forecast days
	}
	CHG += pad
	defer func() { CHG -= pad; use(wMain) }()
	st.LT = -1 // other worlds number trips differently; treat the runner as on foot
	if st.B < st.A {
		st.B = st.A
	}
	sum, n := int64(0), 0
	for i, w := range wFore {
		use(w)
		var tp *[]int32
		if i == 0 {
			tp = times
		}
		tm, _, fs := c.evalFrom(st, seq, t0, lambda, nil, tp)
		if tm >= INF {
			sum += int64(st.A) + 40*3600
		} else {
			sum += int64(fs.Finish)
		}
		n++
	}
	return int32(sum / int64(n))
}

// per-forecast-world finish times of the remaining legs from state st
func (c *CSA) forecastVec(st State, seq []Leg, t0 int32, lambda float64) (mean, worst int32) {
	pad := replanPad
	if os.Getenv("REPLAN_DAYS") != "" {
		pad = 0
	}
	CHG += pad
	defer func() { CHG -= pad; use(wMain) }()
	st.LT = -1
	if st.B < st.A {
		st.B = st.A
	}
	var sum int64
	for _, w := range wFore {
		use(w)
		tm, _, fs := c.evalFrom(st, seq, t0, lambda, nil, nil)
		f := fs.Finish
		if tm >= INF {
			f = st.A + 40*3600
		}
		sum += int64(f)
		if f > worst {
			worst = f
		}
	}
	return int32(sum / int64(len(wFore))), worst
}

func (c *CSA) improve(st State, seq []Leg, t0 int32, lambda float64, rng *rand.Rand) []Leg {
	if os.Getenv("REPLAN_GUARD") != "0" {
		return c.improveGuarded(st, seq, t0, lambda, rng)
	}
	best := append([]Leg(nil), seq...)
	bestF := c.forecast(st, best, t0, lambda, nil)
	deadline := time.Now().Add(time.Duration(replanMs) * time.Millisecond)
	for time.Now().Before(deadline) && len(best) > 1 {
		cand := append([]Leg(nil), best...)
		n := len(cand)
		win := n
		if win > 30 {
			win = 30 // re-plan mostly the near future
		}
		switch rng.Intn(4) {
		case 0, 1: // move a block of 1-4 legs elsewhere
			i := rng.Intn(win)
			l := 1 + rng.Intn(4)
			if i+l > n {
				l = n - i
			}
			blk := append([]Leg(nil), cand[i:i+l]...)
			rest := append(append([]Leg(nil), cand[:i]...), cand[i+l:]...)
			j := rng.Intn(len(rest) + 1)
			if j > win+10 {
				j = win + 10
			}
			if j > len(rest) {
				j = len(rest)
			}
			cand = append(append(append([]Leg(nil), rest[:j]...), blk...), rest[j:]...)
		case 2: // swap two legs
			i, j := rng.Intn(win), rng.Intn(win)
			cand[i], cand[j] = cand[j], cand[i]
		case 3: // ride a leg the other way
			i := rng.Intn(win)
			if f := flip(cand[i]); canon(f).OK {
				cand[i] = f
			}
		}
		if f := c.forecast(st, cand, t0, lambda, nil); f < bestF {
			best, bestF = cand, f
		}
	}
	return best
}

// guarded re-plan: a new order is adopted only if it is better on average over the forecast days by
// at least a minute AND no worse on its worst forecast day. Otherwise the printed plan stands.
func (c *CSA) improveGuarded(st State, seq []Leg, t0 int32, lambda float64, rng *rand.Rand) []Leg {
	best := append([]Leg(nil), seq...)
	bm, bw := c.forecastVec(st, best, t0, lambda)
	baseM, baseW := bm, bw
	deadline := time.Now().Add(time.Duration(replanMs) * time.Millisecond)
	for time.Now().Before(deadline) && len(best) > 1 {
		cand := append([]Leg(nil), best...)
		n := len(cand)
		win := n
		if win > 30 {
			win = 30
		}
		switch rng.Intn(4) {
		case 0, 1:
			i := rng.Intn(win)
			l := 1 + rng.Intn(4)
			if i+l > n {
				l = n - i
			}
			blk := append([]Leg(nil), cand[i:i+l]...)
			rest := append(append([]Leg(nil), cand[:i]...), cand[i+l:]...)
			j := clampI(i+rng.Intn(21)-10, 0, len(rest))
			cand = append(append(append([]Leg(nil), rest[:j]...), blk...), rest[j:]...)
		case 2:
			i, j := rng.Intn(win), rng.Intn(win)
			cand[i], cand[j] = cand[j], cand[i]
		case 3:
			i := rng.Intn(win)
			if f := flip(cand[i]); canon(f).OK {
				cand[i] = f
			}
		}
		if m, w := c.forecastVec(st, cand, t0, lambda); m < bm && w <= bw {
			best, bm, bw = cand, m, w
		}
	}
	if bm < baseM-60 && bw <= baseW {
		nAdopt++
		return best
	}
	return seq
}

var nAdopt int

func (c *CSA) evalReplan(st State, seq []Leg, t0 int32, lambda float64, log *[]Action) (int32, []Leg, State) {
	rng := rand.New(rand.NewSource(1))
	var done []Leg
	var plan []int32
	c.forecast(st, seq, t0, lambda, &plan) // what the timetable promises after each leg
	rem := append([]Leg(nil), seq...)
	for k := 0; len(rem) > 0 && st.NVis < N; k++ {
		L := rem[0]
		rem = rem[1:]
		before := st.NVis
		if c.execLeg(&st, L, log, false) && st.NVis > before {
			done = append(done, L)
		}
		if st.A > t0+40*3600 {
			return INF, done, st
		}
		promised := INF
		if len(plan) > 0 {
			promised, plan = plan[0], plan[1:]
		}
		if len(rem) > 0 && st.NVis < N && (promised >= INF || st.A-promised > replanLag) {
			rem = c.improve(st, rem, t0, lambda, rng)
			nReplans++
			plan = plan[:0]
			c.forecast(st, rem, t0, lambda, &plan)
		}
	}
	return c.complete(st, t0, lambda, log, done)
}


// ---------- RSA: search leg orders directly against many REAL recorded days at once ----------
// All days are loaded once (RSA_DAYS), so scoring a candidate route on every day takes well under a
// second instead of reloading each day per route. The objective is record-attempt upside:
// days under the record first, then the 25th-percentile day (1 attempt in 4), then the best day.
// Mutations are aimed at the legs where real days lose the most time against the timetable.
const RECORD = 21*3600 + 14*60 + 42

type rsaRes struct {
	under       int
	p25, best   int32
	med, mean   int32
	good        int32 // average of the 10th-40th percentile days
	nlegs       int
	times       []int32
	weight      []float64 // per leg: minutes real days fall further behind the timetable on this leg
}

func (a rsaRes) better(b rsaRes) bool {
	if a.under != b.under {
		return a.under > b.under
	}
	return a.energy() < b.energy()
}

// what SA minimises (seconds): mostly the 25th-percentile day, a bit of the typical day, big bonus per record day
func (a rsaRes) energy() float64 {
	return float64(a.good) + 0.2*float64(a.mean) + 0.1*float64(a.best) - 3600*float64(a.under) + 20*float64(a.nlegs)
}

// resolve each leg's direction in the current world exactly like PLAN mode does (direction 0 first)
func resolveDirs(seq []Leg) []Leg {
	out := make([]Leg, 0, len(seq))
	for _, L := range seq {
		L0 := Leg{L.Route, 0, L.From, L.To}
		if canon(L0).OK {
			out = append(out, L0)
		} else if L1 := (Leg{L.Route, 1, L.From, L.To}); canon(L1).OK {
			out = append(out, L1)
		}
	}
	return out
}

var rsaLog *[]Action // debug: when set, runIn records the actions of its next run

func (c *CSA) runIn(w *World, seq []Leg, t0 int32, times *[]int32) int32 {
	use(w)
	if rsaLog != nil {
		defer func() { rsaLog = nil }()
	}
	defer use(wMain)
	rs := resolveDirs(seq)
	st := State{A: t0, B: t0, LT: -1, Vis: w.pre}
	for i := int32(0); i < int32(N); i++ {
		if w.pre.Has(i) {
			st.NVis++
		}
	}
	if len(rs) > 0 {
		st.S = rs[0].From
	}
	tm, _, _ := c.evalFrom(st, rs, t0, 600, rsaLog, times)
	return tm
}

func (c *CSA) rsaEval(seq []Leg, t0 int32, wantWeights bool) rsaRes { return c.rsaEvalOn(wFit, seq, t0, wantWeights) }

var wFit, wVal []*World

func (c *CSA) rsaEvalOn(ws []*World, seq []Leg, t0 int32, wantWeights bool) rsaRes {
	var r rsaRes
	var tt []int32
	if wantWeights {
		c.runIn(wMain, seq, t0, &tt)
		r.weight = make([]float64, len(seq))
	}
	var sum int64
	for _, w := range ws {
		var tm []int32
		var tp *[]int32
		if wantWeights {
			tp = &tm
		}
		x := c.runIn(w, seq, t0, tp)
		if x >= INF {
			x = 40 * 3600
		}
		r.times = append(r.times, x)
		sum += int64(x)
		if wantWeights {
			prev := int32(0)
			for i := 0; i < len(tm) && i < len(tt) && i < len(seq); i++ {
				lag := tm[i] - tt[i]
				if d := lag - prev; d > 0 {
					r.weight[i] += float64(d) / 60
				}
				prev = lag
			}
		}
	}
	srt := append([]int32(nil), r.times...)
	sort.Slice(srt, func(a, b int) bool { return srt[a] < srt[b] })
	r.best, r.p25, r.med = srt[0], srt[len(srt)/4], srt[len(srt)/2]
	r.mean = int32(sum / int64(len(srt)))
	// smooth "good day" score: average of the days ranked 10%..40% (centred on the 1-in-4 day)
	lo, hi := len(srt)/10, (len(srt)*4+9)/10
	var g int64
	for _, x := range srt[lo:hi] {
		g += int64(x)
	}
	r.good = int32(g / int64(hi-lo))
	r.nlegs = len(seq)
	for _, x := range srt {
		if x < RECORD {
			r.under++
		}
	}
	return r
}

// targeted mutation: pick a leg, mostly where real days bleed time, and change something near it
func rsaMutate(seq []Leg, t0 int32, wt []float64, rng *rand.Rand) ([]Leg, int32) {
	use(wMain)
	s := append([]Leg(nil), seq...)
	n := len(s)
	if n < 4 {
		return s, t0
	}
	pick := func() int {
		if len(wt) != n || rng.Intn(4) == 0 {
			return rng.Intn(n)
		}
		tot := 0.0
		for _, x := range wt {
			tot += x + 2
		}
		u := rng.Float64() * tot
		for i, x := range wt {
			u -= x + 2
			if u <= 0 {
				// the loss shows up AT leg i but is often caused by the leg(s) just before it
				return clampI(i-rng.Intn(3), 0, n-1)
			}
		}
		return n - 1
	}
	i := pick()
	near := func(span int) int { return clampI(i+rng.Intn(2*span+1)-span, 0, n-1) }
	switch rng.Intn(11) {
	case 0, 1: // move a short block to somewhere nearby (or anywhere, sometimes)
		k := 1 + rng.Intn(4)
		if i+k > n {
			k = n - i
		}
		blk := append([]Leg(nil), s[i:i+k]...)
		rest := append(append([]Leg(nil), s[:i]...), s[i+k:]...)
		j := clampI(i+rng.Intn(25)-12, 0, len(rest))
		if rng.Intn(5) == 0 {
			j = rng.Intn(len(rest) + 1)
		}
		s = append(append(append([]Leg(nil), rest[:j]...), blk...), rest[j:]...)
	case 2: // swap with a nearby leg
		j := near(5)
		s[i], s[j] = s[j], s[i]
	case 3: // reverse a short block, riding it the other way
		k := 2 + rng.Intn(4)
		if i+k > n {
			k = n - i
		}
		for a, b := i, i+k-1; a <= b; a, b = a+1, b-1 {
			s[a], s[b] = flip(s[b]), flip(s[a])
		}
	case 4: // drop the leg (completion patches the gap)
		s = append(s[:i], s[i+1:]...)
	case 5, 6, 7: // move an endpoint a stop or two: buys or spends connection slack
		cn := canon(s[i])
		if !cn.OK {
			break
		}
		t := &trips[cn.Trip]
		d := int16(rng.Intn(5) - 2)
		if d == 0 {
			d = 1
		}
		if rng.Intn(2) == 0 {
			if q := cn.Q + d; q > cn.P && int(q) < len(t.Stops) {
				s[i].To = t.Stops[q]
			}
		} else if p := cn.P + d; p >= 0 && p < cn.Q {
			s[i].From = t.Stops[p]
		}
	case 8: // another route between the same stations
		ks := keysAt[s[i].From]
		if len(ks) == 0 {
			break
		}
		k := ks[rng.Intn(len(ks))]
		s[i].Route, s[i].Dir = int16(int(k)/N/2), int8(int(k)/N%2)
	case 9: // backup copy of a leg later on: it only costs time on days the first try missed stations
		j := clampI(i+1+rng.Intn(15), 0, n)
		s = append(append(append([]Leg(nil), s[:j]...), s[i]), s[j:]...)
	case 10: // shift the start a few minutes
		t0 += int32((rng.Intn(21) - 10) * 60)
		t0 = int32(clampI(int(t0), 1800, 6*3600))
	}
	return s, t0
}

var nKicks int

func clampI(x, lo, hi int) int {
	if x < lo {
		return lo
	}
	if x > hi {
		return hi
	}
	return x
}

func writeLegs(path string, seq []Leg, t0 int32) {
	type lj struct{ Route, From, To string }
	out := struct {
		T0   int32
		Legs []lj
	}{T0: t0}
	for _, L := range seq {
		out.Legs = append(out.Legs, lj{routes[L.Route], stations[L.From].ID, stations[L.To].ID})
	}
	b, _ := json.MarshalIndent(out, "", " ")
	os.WriteFile(path, b, 0644)
}

func hms6(t int32) string { return fmt.Sprintf("%02d%02d%02d", t/3600, t/60%60, t%60) }

func rsaRun(seq []Leg, t0 int32, secs int, outDir string, seed int64) {
	rng := rand.New(rand.NewSource(seed))
	c := newCSA()
	isVal := map[string]bool{}
	for _, d := range strings.Split(os.Getenv("RSA_VAL"), ",") {
		isVal[strings.TrimSpace(d)] = true
	}
	for _, w := range wFore {
		if isVal[w.name] {
			wVal = append(wVal, w)
		} else {
			wFit = append(wFit, w)
		}
	}
	cur := c.rsaEval(seq, t0, true)
	var bestVal rsaRes
	if len(wVal) > 0 {
		bestVal = c.rsaEvalOn(wVal, seq, t0, false)
	}
	curSeq, curT0 := seq, t0
	best, bestSeq, bestT0 := cur, seq, t0
	f := func(t int32) string { return fmt.Sprintf("%d:%02d:%02d", t/3600, t/60%60, t%60) }
	if os.Getenv("RSA_DUMP") != "" {
		var lg []Action
		rsaLog = &lg
		use(wFit[0])
		tmd := c.runIn(wFit[0], seq, t0, nil)
		fmt.Printf("DUMPRUN %s: %s\n", wFit[0].name, f(tmd))
		use(wFit[0])
		for _, a := range lg {
			r := ""
			if a.Kind == "ride" {
				r = routes[trips[a.Trip].Route]
			}
			fmt.Printf("DUMP %s-%s %-4s %-3s %s -> %s +%d\n", clock(a.T0), clock(a.T1), a.Kind, r, stations[a.From].ID, stations[a.To].ID, a.New)
		}
		use(wMain)
	}
	if os.Getenv("RSA_PERDAY") != "" {
		for i, w := range wFit {
			fmt.Printf("day %s %s\n", w.name, f(cur.times[i]))
		}
	}
	fmt.Printf("RSA start: fit %d days | under %d | good %s | p25 %s | median %s | best %s\n", len(wFit), cur.under, f(cur.good), f(cur.p25), f(cur.med), f(cur.best))
	if len(wVal) > 0 {
		fmt.Printf("           val %d days | under %d | good %s | p25 %s | median %s | best %s\n", len(wVal), bestVal.under, f(bestVal.good), f(bestVal.p25), f(bestVal.med), f(bestVal.best))
	}
	start := time.Now()
	n, acc := 0, 0
	lastImp := time.Now()
	for time.Since(start) < time.Duration(secs)*time.Second {
		frac := time.Since(start).Seconds() / float64(secs)
		T0 := float64(envInt("RSA_T0", 600))
		T := T0 * math.Pow(15.0/T0, frac) // temperature (seconds): RSA_T0 down to 15 s
		cand, ct0 := rsaMutate(curSeq, curT0, cur.weight, rng)
		r := c.rsaEval(cand, ct0, false)
		n++
		dE := r.energy() - cur.energy()
		if dE < 0 || rng.Float64() < math.Exp(-dE/T) {
			r = c.rsaEval(cand, ct0, true) // refresh where-time-is-lost weights for the new route
			cur, curSeq, curT0 = r, cand, ct0
			acc++
			if r.better(best) {
				best, bestSeq, bestT0 = r, cand, ct0
				lastImp = time.Now()
				if len(wVal) == 0 {
					p := fmt.Sprintf("%s/rsa_%s.legs", outDir, hms6(best.p25))
					writeLegs(p, bestSeq, bestT0)
					fmt.Printf("%s NEW BEST under %d | p25 %s | median %s | best day %s | mean %s | legs %d | start %s -> %s\n",
						time.Now().Format("15:04:05"), best.under, f(best.p25), f(best.med), f(best.best), f(best.mean), len(bestSeq), f(bestT0), p)
				} else if v := c.rsaEvalOn(wVal, bestSeq, bestT0, false); v.better(bestVal) {
					// only keep routes that ALSO improve on days the search never sees
					bestVal = v
					p := fmt.Sprintf("%s/rsa_val%s.legs", outDir, hms6(v.p25))
					writeLegs(p, bestSeq, bestT0)
					fmt.Printf("%s NEW BEST (fit good %s p25 %s best %s) | VAL under %d good %s p25 %s median %s best %s | legs %d start %s -> %s\n",
						time.Now().Format("15:04:05"), f(best.good), f(best.p25), f(best.best), v.under, f(v.good), f(v.p25), f(v.med), f(v.best), len(bestSeq), f(bestT0), p)
				}
			}
		}
		// stuck for a while: jump back to the best route
		if time.Since(lastImp) > time.Duration(envInt("RSA_STUCK", secs/8))*time.Second {
			cur, curSeq, curT0 = best, bestSeq, bestT0
			// kick: shake the best route with several random changes at once, then let it settle again
			if k := envInt("RSA_KICK", 0); k > 0 {
				for j := 0; j < 1+rng.Intn(k); j++ {
					curSeq, curT0 = rsaMutate(curSeq, curT0, nil, rng)
				}
				cur = c.rsaEval(curSeq, curT0, true)
				nKicks++
			}
			lastImp = time.Now()
		}
		if n%200 == 0 {
			fmt.Printf("%s kicks %d tried %d (%.1f/s) accepted %d | current good %s | fit best good %s p25 %s | val best good %s p25 %s\n", time.Now().Format("15:04:05"), nKicks, n, float64(n)/time.Since(start).Seconds(), acc, f(cur.good), f(best.good), f(best.p25), f(bestVal.good), f(bestVal.p25))
		}
	}
	fmt.Printf("RSA done: tried %d | best under %d | p25 %s | median %s | best day %s\n", n, best.under, f(best.p25), f(best.med), f(best.best))
}

// ---------- simulated annealing over the leg list ----------
func flip(L Leg) Leg { return Leg{L.Route, 1 - L.Dir, L.To, L.From} }

func mutate(seq []Leg, t0 int32, rng *rand.Rand) ([]Leg, int32) {
	s := append([]Leg(nil), seq...)
	n := len(s)
	if n < 3 {
		return s, t0
	}
	switch rng.Intn(9) {
	case 0: // swap two legs
		i, j := rng.Intn(n), rng.Intn(n)
		s[i], s[j] = s[j], s[i]
	case 1, 2: // move a block of 1-6 legs elsewhere
		k := 1 + rng.Intn(6)
		i := rng.Intn(n)
		if i+k > n {
			k = n - i
		}
		blk := append([]Leg(nil), s[i:i+k]...)
		rest := append(append([]Leg(nil), s[:i]...), s[i+k:]...)
		j := rng.Intn(len(rest) + 1)
		s = append(append(append([]Leg(nil), rest[:j]...), blk...), rest[j:]...)
	case 3: // reverse a block, riding each leg the other way
		k := 2 + rng.Intn(7)
		i := rng.Intn(n)
		if i+k > n {
			k = n - i
		}
		for a, b := i, i+k-1; a <= b; a, b = a+1, b-1 {
			s[a], s[b] = flip(s[b]), flip(s[a])
		}
	case 4: // drop a leg (the greedy finisher will patch any gap)
		i := rng.Intn(n)
		s = append(s[:i], s[i+1:]...)
	case 5, 6: // move a leg's start or end a few stops along its line
		i := rng.Intn(n)
		cn := canon(s[i])
		if !cn.OK {
			break
		}
		t := &trips[cn.Trip]
		d := int16(rng.Intn(7) - 3)
		if rng.Intn(2) == 0 {
			q := cn.Q + d
			if q > cn.P && int(q) < len(t.Stops) {
				s[i].To = t.Stops[q]
			}
		} else {
			p := cn.P + d
			if p >= 0 && p < cn.Q {
				s[i].From = t.Stops[p]
			}
		}
	case 7: // ride a different route between the same two stations
		i := rng.Intn(n)
		ks := keysAt[s[i].From]
		k := ks[rng.Intn(len(ks))]
		r := int16(int(k) / N / 2)
		dir := int8(int(k) / N % 2)
		s[i].Route, s[i].Dir = r, dir
	case 8: // shift the start time
		t0 += int32(rng.Intn(3601) - 1800)
		if t0 < 3*3600 {
			t0 = 3 * 3600
		}
		if t0 > 11*3600 {
			t0 = 11 * 3600
		}
	}
	return s, t0
}

type Sol struct {
	T0   int32
	Seq  []Leg
	Time int32
}

func clock(t int32) string {
	d := ""
	if t >= DAY {
		d = "+1 "
		t -= DAY
	}
	return fmt.Sprintf("%s%02d:%02d:%02d", d, t/3600, t/60%60, t%60)
}
func dur(t int32) string { return fmt.Sprintf("%d:%02d:%02d", t/3600, t/60%60, t%60) }

// ---------- phase 3: station-order representation ----------
// A route = the order in which to first reach each station. Decoding: from
// where you are, take the fastest journey to the next unvisited station in
// the list; every station a train stops at on the way counts.
func (c *CSA) evalPerm(perm []int32, t0 int32, log *[]Action) (int32, State) {
	st := State{S: perm[0], A: t0, B: t0, LT: -1}
	for pass := 0; pass < 3 && st.NVis < N; pass++ {
		for _, s := range perm {
			if st.Vis.Has(s) || s == st.S {
				continue
			}
			c.runT(&st, s, st.A+5*3600, true)
			if c.Arr(s) >= INF {
				if debugPerm {
					fmt.Println("unreachable", stations[s].Name, "from", stations[st.S].Name, clock(st.A), "nvis", st.NVis)
				}
				return INF, st
			}
			st.applyPath(c.pathT(s, false), log)
			if st.NVis == N {
				return st.Finish - st.FirstDep, st
			}
			if st.A > t0+40*3600 {
				return INF, st
			}
		}
		if st.NVis < N && !st.Vis.Has(st.S) { // stuck at an unvisited start: ride one stop anywhere
			k := keysAt[st.S][0]
			d := depsByK[k]
			i := sort.Search(len(d), func(i int) bool { return d[i].Dep >= st.A })
			if i >= len(d) {
				return INF, st
			}
			st.ride(d[i].Trip, d[i].Pos, d[i].Pos+1, log)
		}
	}
	if st.NVis < N {
		return INF, st
	}
	return st.Finish - st.FirstDep, st
}

var debugPerm bool
var near [][]int32 // 12 geographically nearest stations

func visitOrder(log []Action) []int32 {
	var seen Bits
	var out []int32
	for _, a := range log {
		if a.Kind != "ride" {
			continue
		}
		t := &trips[a.Trip]
		for k := a.BPos; k <= a.APos; k++ {
			if !seen.Has(t.Stops[k]) {
				seen.Set(t.Stops[k])
				out = append(out, t.Stops[k])
			}
		}
	}
	return out
}

func mutatePerm(p []int32, t0 int32, rng *rand.Rand, pos []int) ([]int32, int32) {
	n := len(p)
	q := append([]int32(nil), p...)
	switch rng.Intn(10) {
	case 0, 1, 2, 3: // move a block next to a geographic neighbour of its first station
		k := 1 + rng.Intn(25)
		i := 1 + rng.Intn(n-1)
		if i+k > n {
			k = n - i
		}
		blk := append([]int32(nil), q[i:i+k]...)
		if rng.Intn(3) == 0 {
			for a, b := 0, len(blk)-1; a < b; a, b = a+1, b-1 {
				blk[a], blk[b] = blk[b], blk[a]
			}
		}
		rest := append(append([]int32(nil), q[:i]...), q[i+k:]...)
		end := blk[0]
		if rng.Intn(2) == 0 {
			end = blk[len(blk)-1]
		}
		nb := near[end][rng.Intn(len(near[end]))]
		j := -1
		for x, s := range rest {
			if s == nb {
				j = x + rng.Intn(2)
				break
			}
		}
		if j < 1 {
			j = 1 + rng.Intn(len(rest))
		}
		if j > len(rest) {
			j = len(rest)
		}
		q = append(append(append([]int32(nil), rest[:j]...), blk...), rest[j:]...)
	case 4, 5: // move a random block anywhere
		k := 1 + rng.Intn(40)
		i := 1 + rng.Intn(n-1)
		if i+k > n {
			k = n - i
		}
		blk := append([]int32(nil), q[i:i+k]...)
		rest := append(append([]int32(nil), q[:i]...), q[i+k:]...)
		j := 1 + rng.Intn(len(rest))
		q = append(append(append([]int32(nil), rest[:j]...), blk...), rest[j:]...)
	case 6, 7: // reverse a block (ride a stretch the other way)
		k := 2 + rng.Intn(60)
		i := 1 + rng.Intn(n-1)
		if i+k > n {
			k = n - i
		}
		for a, b := i, i+k-1; a < b; a, b = a+1, b-1 {
			q[a], q[b] = q[b], q[a]
		}
	case 8: // swap two stations
		i, j := 1+rng.Intn(n-1), 1+rng.Intn(n-1)
		q[i], q[j] = q[j], q[i]
	case 9:
		if rng.Intn(4) == 0 { // new start station: rotate a block to the front
			i := 1 + rng.Intn(n-1)
			q = append(append([]int32(nil), p[i:]...), p[:i]...)
		} else {
			t0 += int32(rng.Intn(2401) - 1200)
			if t0 < 1800 {
				t0 = 1800
			}
			if t0 > 11*3600 {
				t0 = 11 * 3600
			}
		}
	}
	return q, t0
}

type PSol struct {
	T0   int32
	P    []int32
	Time int32
}

func annealPerm(seeds []PSol, secs int, seed int64) PSol {
	near = make([][]int32, N)
	for a := 0; a < N; a++ {
		idx := make([]int32, 0, N)
		for b := 0; b < N; b++ {
			if b != a {
				idx = append(idx, int32(b))
			}
		}
		sort.Slice(idx, func(x, y int) bool {
			return haversine(stations[a], stations[idx[x]]) < haversine(stations[a], stations[idx[y]])
		})
		near[a] = idx[:12]
	}
	best := seeds[0]
	var mu sync.Mutex
	var wg sync.WaitGroup
	start := time.Now()
	deadline := start.Add(time.Duration(secs) * time.Second)
	var evals int64
	for w := 0; w < runtime.GOMAXPROCS(0); w++ {
		wg.Add(1)
		go func(w int) {
			defer wg.Done()
			c := newCSA()
			rng := rand.New(rand.NewSource(seed*31337 + int64(w)))
			cur := seeds[w%len(seeds)]
			for it := 1; time.Now().Before(deadline); it++ {
				frac := time.Since(start).Seconds() / float64(secs)
				T := 600 * math.Pow(3.0/600, frac)
				q, t0 := mutatePerm(cur.P, cur.T0, rng, nil)
				tm, _ := c.evalPerm(q, t0, nil)
				if tm < INF && (tm <= cur.Time || rng.Float64() < math.Exp(-float64(tm-cur.Time)/T)) {
					cur = PSol{t0, q, tm}
					mu.Lock()
					if tm < best.Time {
						best = cur
						fmt.Printf("  [%4.0fs] perm worker %d new best %s\n", time.Since(start).Seconds(), w, dur(tm))
					}
					mu.Unlock()
				}
				if it%2000 == 0 {
					mu.Lock()
					evals += 2000
					if cur.Time > best.Time+900 {
						cur = best
					}
					mu.Unlock()
				}
			}
		}(w)
	}
	wg.Wait()
	fmt.Printf("perm annealing evals: ~%d\n", evals)
	return best
}

func writePlan(path string, tm int32, st State, log []Action) {
	type J struct {
		Kind, Route, TripID, From, To, FromID, ToID, T0, T1 string
		T0s, T1s                                          int32
		DayOffset                                         int32
		BoardSeq, AlightSeq                               int16
		New                                               int
		Meters                                            float64
		Stops                                             []string
	}
	var js []J
	for _, a := range log {
		j := J{Kind: a.Kind, From: stations[a.From].Name, To: stations[a.To].Name, FromID: stations[a.From].ID, ToID: stations[a.To].ID,
			T0: clock(a.T0), T1: clock(a.T1), T0s: a.T0, T1s: a.T1, New: a.New, Meters: a.Meters}
		if a.Kind == "ride" {
			tr := &trips[a.Trip]
			j.Route, j.TripID, j.DayOffset, j.BoardSeq, j.AlightSeq = routes[tr.Route], tr.ID, tr.Off, a.BPos, a.APos
			for k := a.BPos; k <= a.APos; k++ {
				j.Stops = append(j.Stops, stations[tr.Stops[k]].ID)
			}
		}
		js = append(js, j)
	}
	f, _ := os.Create(path)
	enc := json.NewEncoder(f)
	enc.SetIndent("", " ")
	enc.Encode(map[string]any{"total_seconds": tm, "total": dur(tm), "first_dep": clock(st.FirstDep), "finish": clock(st.Finish),
		"chg_s": CHG, "run_mps": RUN_MPS, "detour": DETOUR, "walk_overhead_s": WALK_OH, "stations": N, "actions": js})
	f.Close()
}

func main() {
	// safety: decode-only runs (PLAN) can wander on disrupted real days; never let one run forever
	if os.Getenv("PLAN") != "" {
		lim := 45 * time.Second
		if os.Getenv("REPLAN") != "" || os.Getenv("LIVE") != "" {
			lim = 400 * time.Second
			if n := len(strings.Split(os.Getenv("LIVE_TESTS"), ",")); strings.Contains(os.Getenv("LIVE_MODES"), "resolve") {
				lim = time.Duration(120+n*(60+envInt("RS_MAX", 15)*envInt("RS_MS", 10000)/1000*2)) * time.Second
			}
		}
		if os.Getenv("RSA_DAYS") != "" {
			lim = time.Duration(envInt("RSA_SECS", 600)+300) * time.Second
		}
		go func() { time.Sleep(lim); fmt.Println("TIMEOUT: decode exceeded time limit"); os.Exit(3) }()
	}
	secs := flag.Int("secs", 300, "seconds of annealing")
	chg := flag.Int("chg", 120, "same-station transfer seconds")
	mps := flag.Float64("mps", 3.13, "running speed m/s (3.13 = 7 mph)")
	out := flag.String("out", "/Users/arakelian/Desktop/garden/subway/plan.json", "output plan")
	seed := flag.Int64("seed", 1, "random seed")
	psecs := flag.Int("psecs", 300, "seconds of station-order annealing")
	permIn := flag.String("perm", "", "resume from saved station order (.perm file)")
	legsIn := flag.String("legs", "", "hand-written seed route: JSON {T0, Legs:[{Route,From,To}]}")
	flag.Parse()
	// rp2 binary is replay-only: never start the GRASP/SA route search, whatever env got lost (a zsh
	// non-split "$C" once launched it at 300% CPU), and never use more than one core.
	runtime.GOMAXPROCS(1)
	if os.Getenv("PLAN") == "" || *legsIn == "" {
		fmt.Println("rp2 solver is replay-only: needs PLAN=1 and -legs (refusing to start a route search)")
		os.Exit(2)
	}
	CHG, RUN_MPS = int32(*chg), *mps
	t := time.Now()
	load()
	fmt.Printf("loaded %d stations, %d trips (2 days), %d connections in %v\n", N, len(trips), len(conns), time.Since(t).Round(time.Millisecond))

	// decode-only mode runs straight after loading (no GRASP warm-up: it is not needed and can take >30 s on real days)
	if *legsIn != "" && os.Getenv("PLAN") != "" {
		// quick hand-planning mode: decode the legs as written, print the timeline and what is missing
		noComplete = os.Getenv("COMPLETE") == ""
		b, _ := os.ReadFile(*legsIn)
		var sv struct {
			T0   int32
			Legs []struct{ Route, From, To string }
		}
		json.Unmarshal(b, &sv)
		var seq []Leg
		for _, l := range sv.Legs {
			ri, ok := routeIdx[l.Route]
			fa, ok1 := stIdx[l.From]
			fb, ok2 := stIdx[l.To]
			found := false
			if ok && ok1 && ok2 {
				// RSA mode: a leg only has to exist in SOME loaded world. Checking only the main world
				// (the timetable by default) silently dropped legs that run only on real days (e.g. a
				// 2 train diverted via Fulton St [418]), so the same legs scored differently depending
				// on which world was "main". runIn/resolveDirs re-resolve each leg per world anyway and
				// drop it in worlds where it does not exist, exactly like a standalone PLAN decode does.
				ws := []*World{wMain}
				if os.Getenv("RSA_DAYS") != "" || os.Getenv("LIVE_TESTS") != "" {
					ws = append(ws, wFore...)
				}
			wl:
				for _, w := range ws {
					use(w)
					for _, d := range []int8{0, 1} {
						if L := (Leg{ri, d, fa, fb}); canon(L).OK {
							seq = append(seq, L)
							found = true
							break wl
						}
					}
				}
				use(wMain)
			}
			if !found {
				fmt.Println("BAD LEG:", l)
			}
		}
		if os.Getenv("RSA_DAYS") != "" {
			out := os.Getenv("RSA_OUT")
			if out == "" {
				out = "."
			}
			rsaRun(seq, sv.T0, envInt("RSA_SECS", 600), out, int64(envInt("RSA_SEED", 1)))
			return
		}
		if os.Getenv("MONO_TEST") != "" {
			monoTest(seq, sv.T0)
			return
		}
		if os.Getenv("LIVE_TESTS") != "" {
			liveBatch(seq, sv.T0)
			return
		}
		c := newCSA()
		if xExec && os.Getenv("EXPAND") != "0" {
			// (a) auto-expand: decode the route once on the main world (old executor, at EXPAND_CHG, default = -chg)
			// and write every ride out as an explicit leg; the replay below then runs them literally.
			saveC := CHG
			CHG = int32(envInt("EXPAND_CHG", int(CHG)))
			n0 := len(seq)
			seq = c.expandLegs(wMain, startState(wMain, seq, sv.T0), seq, sv.T0, false)
			CHG = saveC
			fmt.Printf("expanded %d legs -> %d explicit legs (main world, chg %d)\n", n0, len(seq), envInt("EXPAND_CHG", int(CHG)))
		}
		var lg []Action
		tmP, _, st := c.eval(seq, sv.T0, 600, &lg)
		if os.Getenv("PLANOUT") != "" {
			writePlan(os.Getenv("PLANOUT"), tmP, st, lg)
		}
		cnt := 0
		for _, a := range lg {
			r := ""
			if a.Kind == "ride" {
				r = routes[trips[a.Trip].Route]
			}
			cnt += a.New
			fmt.Printf("%s-%s %-4s %-3s %-30.30s -> %-30.30s +%-2d %3d\n", clock(a.T0), clock(a.T1), a.Kind, r, stations[a.From].Name, stations[a.To].Name, a.New, cnt)
		}
		if wStatic != nil {
			fmt.Printf("replans: %d (adopted %d) | forecast days %s\n", nReplans, nAdopt, os.Getenv("REPLAN_DAYS"))
			if liveOn {
				fmt.Printf("live: mode=%s H=%ds lag=%ds margin=%ds futures=%v builds=%d ridetrig=%d tighttrig=%d alight=%d leakcheck=%d\n",
					liveMode, liveH, liveLag, liveMargin, foreNames, liveBuilds, nRideTrig, nTightTrig, nRideAdopt, liveLeak)
			}
			if liveOn {
				fmt.Printf("live: H=%ds lag=%ds margin=%ds builds=%d leakcheck=%d\n", liveH, liveLag, liveMargin, liveBuilds, liveLeak)
			}
		}
		// elapsed = first train -> arrival at the last NEW station (the challenge clock; same as
		// verify.py and RSA). Riding on after that does not count. Incomplete runs have no finish,
		// so they still report now - first train.
		el := st.A - st.FirstDep
		if st.NVis == N {
			el = st.Finish - st.FirstDep
		}
		fmt.Printf("covered %d/%d, first train %s, now %s, elapsed %s\nMISSING:", st.NVis, N, clock(st.FirstDep), clock(st.A), dur(el))
		for i := int32(0); i < int32(N); i++ {
			if !st.Vis.Has(i) {
				fmt.Printf(" %s[%s]", stations[i].Name, stations[i].ID)
			}
		}
		fmt.Println()
		return
	}

	// ---- phase 1: randomized greedy starts (GRASP) ----
	terminals := []string{"H11", "H15", "201", "501", "601", "701", "D01", "A02", "101", "247", "257", "J21", "G05", "L29", "M01", "R27", "D43", "A65", "H11"}
	lambdas := []float64{0, 300, 900, 1800}
	var mu sync.Mutex
	var pool []Sol
	var failN []int
	var wg sync.WaitGroup
	W := runtime.GOMAXPROCS(0)
	jobs := make(chan int, 10000)
	for w := 0; w < W; w++ {
		wg.Add(1)
		go func(w int) {
			defer wg.Done()
			c := newCSA()
			rng := rand.New(rand.NewSource(*seed*1000 + int64(w)))
			for j := range jobs {
				term := terminals[j%len(terminals)]
				s0, ok := stIdx[term]
				if !ok {
					continue
				}
				t0 := int32(1800 + rng.Intn(7*3600))
				lam := lambdas[rng.Intn(len(lambdas))]
				st := State{S: s0, A: t0, B: t0, LT: -1}
				var seq []Leg
				for steps := 0; st.NVis < N && steps < 500 && st.A < t0+40*3600; steps++ {
					L, ok := c.greedyStep(&st, lam, rng, 1+rng.Intn(3))
					if !ok {
						break
					}
					before := st.NVis
					c.execLeg(&st, L, nil, true)
					if st.NVis > before {
						seq = append(seq, L)
					}
				}
				if st.NVis < N {
					mu.Lock()
					failN = append(failN, st.NVis)
					mu.Unlock()
					continue
				}
				tm, done, _ := c.eval(seq, t0, 600, nil)
				mu.Lock()
				pool = append(pool, Sol{t0, done, tm})
				mu.Unlock()
			}
		}(w)
	}
	for j := 0; j < 40*W; j++ {
		jobs <- j
	}
	close(jobs)
	wg.Wait()

	if *legsIn != "" {
		b, _ := os.ReadFile(*legsIn)
		var sv struct {
			T0   int32
			Legs []struct{ Route, From, To string }
		}
		json.Unmarshal(b, &sv)
		var seq []Leg
		for _, l := range sv.Legs {
			ri, ok := routeIdx[l.Route]
			fa, ok1 := stIdx[l.From]
			fb, ok2 := stIdx[l.To]
			if !ok || !ok1 || !ok2 {
				fmt.Println("seed leg skipped (unknown):", l)
				continue
			}
			found := false
			for _, d := range []int8{0, 1} { // work out which direction goes From -> To
				L := Leg{ri, d, fa, fb}
				if canon(L).OK {
					seq = append(seq, L)
					found = true
					break
				}
			}
			if !found {
				fmt.Println("seed leg skipped (no such train):", l)
			}
		}
		c := newCSA()
		tm, done, st := c.eval(seq, sv.T0, 600, nil)
		fmt.Printf("hand seed: %s (first train %s), %d legs kept\n", dur(tm), clock(st.FirstDep), len(done))
		if os.Getenv("SEEDLOG") != "" {
			var lg []Action
			c.eval(seq, sv.T0, 600, &lg)
			for _, a := range lg {
				r := ""
				if a.Kind == "ride" {
					r = routes[trips[a.Trip].Route]
				}
				fmt.Printf("  %s-%s %-4s %-3s %-32s -> %-32s new %d\n", clock(a.T0), clock(a.T1), a.Kind, r, stations[a.From].Name, stations[a.To].Name, a.New)
			}
		}
		pool = pool[:0] // start every worker from the hand seed
		for k := 0; k < 8; k++ {
			pool = append(pool, Sol{sv.T0, done, tm})
		}
	}
	sort.Slice(pool, func(a, b int) bool { return pool[a].Time < pool[b].Time })
	if len(pool) == 0 {
		fmt.Println("no complete greedy routes; failures reached:", failN)
		os.Exit(1)
	}
	fmt.Printf("greedy: %d complete routes, best %s, median %s (%.0fs)\n", len(pool), dur(pool[0].Time), dur(pool[len(pool)/2].Time), time.Since(t).Seconds())

	// ---- phase 2: simulated annealing from the best greedy routes ----
	best := pool[0]
	deadline := time.Now().Add(time.Duration(*secs) * time.Second)
	start := time.Now()
	var bestMu sync.Mutex
	for w := 0; w < W; w++ {
		wg.Add(1)
		go func(w int) {
			defer wg.Done()
			c := newCSA()
			rng := rand.New(rand.NewSource(*seed*7777 + int64(w)))
			cur := pool[w%min(len(pool), 4)]
			it := 0
			for time.Now().Before(deadline) {
				frac := time.Since(start).Seconds() / float64(*secs)
				T := 900 * math.Pow(5.0/900, frac) // temperature: 15 min -> 5 s
				seq, t0 := mutate(cur.Seq, cur.T0, rng)
				tm, done, _ := c.eval(seq, t0, 600, nil)
				it++
				bestMu.Lock()
				atomicEvals++
				bestMu.Unlock()
				if tm < INF && (tm <= cur.Time || rng.Float64() < math.Exp(-float64(tm-cur.Time)/T)) {
					cur = Sol{t0, done, tm}
					bestMu.Lock()
					if tm < best.Time {
						best = cur
						fmt.Printf("  [%4.0fs] worker %d new best %s (%d legs)\n", time.Since(start).Seconds(), w, dur(tm), len(done))
						if *out != "" {
							writeLegs(*out+".legs", done, t0) // the leg-search best (the final output below comes from the station-order phase)
						}
					}
					bestMu.Unlock()
				}
				// occasionally restart from the global best
				if it%3000 == 0 {
					bestMu.Lock()
					if cur.Time > best.Time+600 {
						cur = best
					}
					bestMu.Unlock()
				}
			}
		}(w)
	}
	wg.Wait()
	fmt.Printf("annealing evals: %d\n", atomicEvals)

	// ---- phase 3: anneal the station order ----
	c := newCSA()
	var seedLog []Action
	c.eval(best.Seq, best.T0, 600, &seedLog)
	p0 := visitOrder(seedLog)
	t00 := best.T0
	if *permIn != "" { // resume from a saved order
		b, _ := os.ReadFile(*permIn)
		var sv struct {
			T0  int32
			P   []int32
			IDs []string
		}
		json.Unmarshal(b, &sv)
		if len(sv.IDs) > 0 { // station IDs (e.g. an outside tour): map, then slot in any missing stations
			var have Bits
			sv.P = nil
			for _, id := range sv.IDs {
				if i, ok := stIdx[id]; ok && !have.Has(i) {
					have.Set(i)
					sv.P = append(sv.P, i)
				}
			}
			for m := int32(0); m < int32(N); m++ {
				if have.Has(m) {
					continue
				}
				bi, bd := 0, 1e18
				for k, x := range sv.P {
					if d := haversine(stations[m], stations[x]); d < bd {
						bi, bd = k, d
					}
				}
				sv.P = append(sv.P[:bi+1], append([]int32{m}, sv.P[bi+1:]...)...)
				have.Set(m)
			}
		}
		p0, t00 = sv.P, sv.T0
	}
	debugPerm = true
	tp, _ := c.evalPerm(p0, t00, nil)
	debugPerm = false
	fmt.Printf("station-order seed decodes to %s\n", dur(tp))
	pb := annealPerm([]PSol{{t00, p0, tp}}, *psecs, *seed)
	if b, err := json.Marshal(map[string]any{"T0": pb.T0, "P": pb.P}); err == nil {
		os.WriteFile(*out+".perm", b, 0644)
	}

	// ---- output ----
	var log []Action
	tm, st := c.evalPerm(pb.P, pb.T0, &log)
	fmt.Printf("\nBEST ROUTE: %s  (first train %s, last new station %s), %d/%d stations, ~%.1f km on foot\n",
		dur(tm), clock(st.FirstDep), clock(st.Finish), st.NVis, N, st.WalkM/1000)
	writePlan(*out, tm, st, log)
	fmt.Println("wrote", *out)
}


// =====================================================================================================
// LIVE: a missed-connection replanner that only knows what the MTA app would show.
//
// The runner rides the REAL recorded day (wMain). To plan at clock time `now` they build merged forecast
// worlds (one per "future" world F) holding:
//   * real-day trains that left their first terminal before E = now + LIVE_H (default 25 min). Their
//     recorded times are used only for stops reached before E. From the first stop at/after E the times are
//     EXTRAPOLATED: last known real time + the published timetable's median running time per segment
//     (a train running 6 min late stays 6 min late, like an app prediction).
//   * trains of F whose first departure is at/after E. F = another recorded weekday from LIVE_POOL (never
//     the replayed day: load() drops it and panics if it slips through), or the published timetable when
//     no pool is given.
// Real trains starting at/after E and every recorded time at/after E are never copied into a merged world.
// buildLive() re-checks this on every build (liveLeak counter, printed; must be 0).
// A plan's EXPECTED finish = mean forecast finish over the K merged worlds (+ LIVE_RISK % of worst-mean).
//
// LIVE_MODE=proactive (default): at every leg boundary AND every LIVE_RIDE_EVERY s while riding, forecast
//   the plan in world 0; re-plan if the forecast slipped > LIVE_LAG s, or if the next connection is
//   "tight" (adding LIVE_TIGHT s to the transfer makes the runner later by > 2 min). A plan adopted while
//   riding can mean getting off right here.
// LIVE_MODE=reactive: re-plan only at leg boundaries, after the runner is already LIVE_LAG s behind the
//   clock times the current plan promised.
// Either way a new plan is adopted only if its expected finish beats the current plan's by LIVE_MARGIN s
// and its worst world is not worse by more than LIVE_MARGIN s.
// =====================================================================================================
var liveOn = os.Getenv("LIVE") != ""
var liveMode = func() string { if m := os.Getenv("LIVE_MODE"); m != "" { return m }; return "proactive" }()
var liveH = int32(envInt("LIVE_H", 1500))
var liveLag = int32(envInt("LIVE_LAG", 240))
var liveMargin = int32(envInt("LIVE_MARGIN", 300))
var liveMs = envInt("LIVE_MS", 1000)
var liveWin = envInt("LIVE_WIN", 25)
var liveTight = int32(envInt("LIVE_TIGHT", 75))
var liveRideEvery = int32(envInt("LIVE_RIDE_EVERY", 300))
var liveRisk = float64(envInt("LIVE_RISK", 0)) / 100
var liveNoSkip = os.Getenv("LIVE_NOSKIP") != ""
var liveVerbose = os.Getenv("LIVE_V") != ""
var liveW []*World
var liveFins []int32 // per-world full-decode finishes of the last liveScore call
var liveWins int
var liveAgree = float64(envInt("LIVE_AGREE", 75)) / 100 // share of forecast worlds that must favour a new plan
var livePoolN int // forecast-pool days loaded (wFore[1 : 1+livePoolN])
var liveM = envInt("LIVE_M", 8) // candidate score looks this many legs ahead
var liveAt []int32
var liveBuilds, liveLeak, nRideTrig, nTightTrig, nRideAdopt int

var segRT map[[3]int32]int32
var segAny map[[2]int32]int32

func initSeg() {
	acc := map[[3]int32][]int32{}
	acc2 := map[[2]int32][]int32{}
	for _, t := range wStatic.trips {
		if t.Off != 0 {
			continue
		}
		for i := 0; i+1 < len(t.Stops); i++ {
			d := t.Arr[i+1] - t.Arr[i]
			k3, k2 := [3]int32{int32(t.Route), t.Stops[i], t.Stops[i+1]}, [2]int32{t.Stops[i], t.Stops[i+1]}
			acc[k3] = append(acc[k3], d)
			acc2[k2] = append(acc2[k2], d)
		}
	}
	med := func(v []int32) int32 {
		sort.Slice(v, func(a, b int) bool { return v[a] < v[b] })
		return v[len(v)/2]
	}
	segRT, segAny = map[[3]int32]int32{}, map[[2]int32]int32{}
	for k, v := range acc {
		segRT[k] = med(v)
	}
	for k, v := range acc2 {
		segAny[k] = med(v)
	}
}

func segTime(route int16, a, b int32) int32 {
	if d, ok := segRT[[3]int32{int32(route), a, b}]; ok {
		return d
	}
	if d, ok := segAny[[2]int32{a, b}]; ok {
		return d
	}
	return 30 + int32(haversine(stations[a], stations[b])/10) // never scheduled (diversion): ~10 m/s + stop
}

// buildLive: the merged world the runner may plan in at clock time `now`, with future world fut
func buildLive(now int32, fut *World) *World {
	E := now + liveH
	nR := len(wMain.trips)
	w := &World{foot: wMain.foot, footM: wMain.footM, pre: wMain.pre, name: "live+" + fut.name}
	w.trips = make([]Trip, nR+len(fut.trips))
	for i := range wMain.trips {
		t := &wMain.trips[i]
		if len(t.Stops) < 2 || t.Dep[0] >= E || t.Arr[len(t.Arr)-1] < now {
			w.trips[i] = Trip{Route: t.Route, Dir: t.Dir} // not started by E (unknowable) or already finished
			continue
		}
		if t.Arr[len(t.Arr)-1] < E && t.Dep[len(t.Dep)-1] < E {
			w.trips[i] = *t // every time of this trip is inside the live window
			continue
		}
		nt := Trip{Route: t.Route, Dir: t.Dir, ID: t.ID, Off: t.Off, Stops: t.Stops,
			Arr: make([]int32, len(t.Stops)), Dep: make([]int32, len(t.Stops))}
		known := true
		for k := range t.Stops {
			if known && t.Arr[k] < E {
				nt.Arr[k] = t.Arr[k]
			} else {
				known = false
				nt.Arr[k] = nt.Dep[k-1] + segTime(t.Route, t.Stops[k-1], t.Stops[k]) // k>0 since Dep[0] < E
			}
			if known && t.Dep[k] < E {
				nt.Dep[k] = t.Dep[k]
			} else {
				known = false
				nt.Dep[k] = nt.Arr[k]
			}
		}
		w.trips[i] = nt
	}
	for j := range fut.trips {
		t := &fut.trips[j]
		if len(t.Stops) < 2 || t.Dep[0] < E {
			w.trips[nR+j] = Trip{Route: t.Route, Dir: t.Dir} // started before E: the real counterpart covers it
			continue
		}
		w.trips[nR+j] = *t
	}
	finishLive(w, now, E, nR, fut)
	// information-limit audit: any recorded time >= E surviving on a real trip counts as a leak
	for ti := 0; ti < nR; ti++ {
		t, r := &w.trips[ti], &wMain.trips[ti]
		if len(t.Stops) == 0 {
			continue
		}
		if r.Dep[0] >= E {
			liveLeak++
		}
		for k := range t.Stops {
			if r.Arr[k] >= E && (k == 0 || t.Arr[k] != t.Dep[k-1]+segTime(t.Route, t.Stops[k-1], t.Stops[k])) {
				liveLeak++
			}
			if r.Dep[k] >= E && t.Dep[k] != t.Arr[k] {
				liveLeak++
			}
		}
	}
	liveBuilds++
	return w
}

// finishLive: given w.trips = [nR "known" trips (live/predicted)] + [future world's trips, emptied if they
// start before E], build connections, departure index and leg patterns (the timetable's).
func finishLive(w *World, now, E int32, nR int, fut *World) {
	var rc []Conn
	for ti := 0; ti < nR; ti++ {
		t := &w.trips[ti]
		for i := 0; i+1 < len(t.Stops); i++ {
			if t.Dep[i] >= now {
				rc = append(rc, Conn{t.Dep[i], t.Arr[i+1], t.Stops[i], t.Stops[i+1], int32(ti), int16(i)})
			}
		}
	}
	sort.Slice(rc, func(a, b int) bool {
		if rc[a].Dep != rc[b].Dep {
			return rc[a].Dep < rc[b].Dep
		}
		return rc[a].Arr < rc[b].Arr
	})
	sc := fut.conns[sort.Search(len(fut.conns), func(i int) bool { return fut.conns[i].Dep >= E }):]
	w.conns = make([]Conn, 0, len(rc)+len(sc))
	i, j := 0, 0
	for i < len(rc) || j < len(sc) {
		for j < len(sc) && len(w.trips[nR+int(sc[j].Trip)].Stops) == 0 {
			j++
		}
		if j < len(sc) && (i >= len(rc) || sc[j].Dep < rc[i].Dep) {
			cn := sc[j]
			cn.Trip += int32(nR)
			w.conns = append(w.conns, cn)
			j++
		} else if i < len(rc) {
			w.conns = append(w.conns, rc[i])
			i++
		}
	}
	w.depsByK = make([][]DepEv, len(routes)*2*N)
	for ti := range w.trips {
		t := &w.trips[ti]
		for i := 0; i+1 < len(t.Stops); i++ {
			if t.Dep[i] >= now {
				k := (int(t.Route)*2+int(t.Dir))*N + int(t.Stops[i])
				w.depsByK[k] = append(w.depsByK[k], DepEv{t.Dep[i], int32(ti), int16(i)})
			}
		}
	}
	w.keysAt = make([][]int32, N)
	for k := range w.depsByK {
		if d := w.depsByK[k]; len(d) > 0 {
			sort.Slice(d, func(a, b int) bool { return d[a].Dep < d[b].Dep })
			w.keysAt[k%N] = append(w.keysAt[k%N], int32(k))
		}
	}
	w.canon = make(map[Leg]Canon, len(wStatic.canon)) // leg stop patterns: the timetable's
	for k, v := range wStatic.canon {
		w.canon[k] = v
	}
}

// ---------- GTFS-RT interface (for the live shadow run) ----------
// Pred = one train in a GTFS-RT snapshot: its predicted stop times (seconds after service-day midnight,
// same clock as the timetable; stop IDs are GTFS parent or child IDs, e.g. "R16" or "R16N").
type PredStop struct {
	Stop     string
	Arr, Dep int32
}
type Pred struct {
	Trip, Route string
	Dir         int8
	Stops       []PredStop
}

// buildPredWorld: the forecast world at clock `now` from a GTFS-RT snapshot instead of a recorded day.
//   * every train in the feed, with its predicted times (stops already passed are kept as they are);
//     stops past the feed's last prediction are NOT invented
//   * plus trains of `fut` (the timetable, or another recorded day) whose first departure is at/after
//     E = now + horizon (horizon<=0: LIVE_H). Trains of fut that start earlier are assumed to be in the feed.
// Use it exactly like buildLive: put the result in liveW[i] (one per future world) and call evalResolve.
func buildPredWorld(now int32, preds []Pred, fut *World, horizon int32) *World {
	if horizon <= 0 {
		horizon = liveH
	}
	E := now + horizon
	par := func(id string) (int32, bool) {
		if i, ok := stIdx[id]; ok {
			return i, true
		}
		if n := len(id); n > 1 && (id[n-1] == 'N' || id[n-1] == 'S') {
			i, ok := stIdx[id[:n-1]]
			return i, ok
		}
		return 0, false
	}
	var known []Trip
	for _, p := range preds {
		ri, ok := routeIdx[p.Route]
		if !ok {
			continue
		}
		t := Trip{Route: ri, Dir: p.Dir, ID: "rt:" + p.Trip}
		for _, s := range p.Stops {
			si, ok := par(s.Stop)
			if !ok {
				continue
			}
			a, d := s.Arr, s.Dep
			if a == 0 {
				a = d
			}
			if d == 0 {
				d = a
			}
			if len(t.Stops) > 0 && (si == t.Stops[len(t.Stops)-1] || a < t.Dep[len(t.Dep)-1]) {
				continue // duplicate stop or time going backwards: drop that stop
			}
			t.Stops = append(t.Stops, si)
			t.Arr = append(t.Arr, a)
			t.Dep = append(t.Dep, d)
		}
		if len(t.Stops) >= 2 {
			known = append(known, t)
		}
	}
	nR := len(known)
	w := &World{foot: wStatic.foot, footM: wStatic.footM, pre: wStatic.pre, name: "rt+" + fut.name}
	w.trips = make([]Trip, nR+len(fut.trips))
	copy(w.trips, known)
	for j := range fut.trips {
		t := &fut.trips[j]
		if len(t.Stops) < 2 || t.Dep[0] < E {
			w.trips[nR+j] = Trip{Route: t.Route, Dir: t.Dir}
			continue
		}
		w.trips[nR+j] = *t
	}
	finishLive(w, now, E, nR, fut)
	return w
}

// liveBuilder makes the forecast world for clock `now` and future world f. Replay: buildLive (recorded day
// cut at now+LIVE_H). Shadow run: set it to func(now, f) { return buildPredWorld(now, latestPreds(), f, 0) }.
var liveBuilder = buildLive

// (re)build merged worlds for clock `now`; all=false refreshes only world 0 (cheap trigger checks)
func liveEnsure(now int32, all bool) {
	for i, f := range liveFutures() {
		if i > 0 && !all {
			break
		}
		if liveW[i] == nil || now-liveAt[i] >= 60 || now < liveAt[i] {
			liveW[i], liveAt[i] = liveBuilder(now, f), now
		}
	}
}

func liveFutures() []*World {
	if livePoolN > 0 && os.Getenv("LIVE_FUT") != "timetable" {
		return wFore[1 : 1+livePoolN] // other recorded days (never a test day: load() checks)
	}
	return wFore[:1] // the timetable
}

func liveCanon(seq []Leg) {
	use(wStatic)
	for _, L := range seq {
		canon(L)
		canon(flip(L))
	}
	use(wMain)
}

// run legs rigidly from st in the CURRENT world, then greedy completion -> forecast finish clock.
// states (optional) receives the state BEFORE each leg (prefix re-use in the search).
func (c *CSA) liveRun(st State, seq []Leg, t0 int32, states *[]State) int32 {
	if st.B < st.A {
		st.B = st.A
	}
	for i := range seq {
		if states != nil {
			*states = append(*states, st)
		}
		if st.NVis == N {
			continue
		}
		c.step(&st, seq, i, nil)
		if st.A > t0+40*3600 {
			return st.A + 40*3600
		}
	}
	tm, _, fs := c.complete(st, t0, 600, nil, nil)
	if tm >= INF {
		return st.A + 40*3600
	}
	return fs.Finish
}

func reverseFlip(seq []Leg, i, j int) {
	for a, b := i, j; a < b; a, b = a+1, b-1 {
		seq[a], seq[b] = seq[b], seq[a]
	}
	for k := i; k <= j; k++ {
		seq[k] = flip(seq[k])
	}
}

// expected-finish score over all merged worlds, starting at leg i0 from saved per-world states
func (c *CSA) liveScore(st State, bs [][]State, cand []Leg, i0 int, t0 int32, keep bool) (float64, int32, [][]State) {
	var sum int64
	var worst int32
	var ns [][]State
	liveFins = liveFins[:0]
	for w := range liveW {
		use(liveW[w])
		start := st
		if i0 > 0 {
			start = bs[w][i0]
		}
		var sp *[]State
		if keep {
			s := []State{}
			if i0 > 0 {
				s = append(s, bs[w][:i0]...)
			}
			sp = &s
		}
		f := c.liveRun(start, cand[i0:], t0, sp)
		liveFins = append(liveFins, f)
		if keep {
			ns = append(ns, *sp)
		}
		sum += int64(f)
		if f > worst {
			worst = f
		}
	}
	mean := float64(sum) / float64(len(liveW))
	return mean + liveRisk*(float64(worst)-mean), worst, ns
}

// cheap candidate score: clock after the next liveM legs + rate s per still-unvisited station,
// mean over the merged worlds. bs = per-world states before each of the first liveM legs.
func (c *CSA) liveCheap(st State, bs [][]State, cand []Leg, i0 int, rate float64, keep bool) (float64, [][]State) {
	var sum float64
	var ns [][]State
	m := min(liveM, len(cand))
	for w := range liveW {
		use(liveW[w])
		x := st
		if i0 > 0 {
			x = bs[w][i0]
		}
		if x.B < x.A {
			x.B = x.A
		}
		var sv []State
		if keep {
			sv = append(sv, bs[w][:i0]...)
		}
		for k := i0; k < m; k++ {
			if keep {
				sv = append(sv, x)
			}
			if x.NVis < N {
				c.execLeg(&x, cand[k], nil, false)
			}
		}
		t := float64(x.A)
		if x.NVis == N {
			t = float64(x.Finish)
		}
		sum += t + rate*float64(N-x.NVis)
		ns = append(ns, sv)
	}
	return sum / float64(len(liveW)), ns
}

// hill-climb the remaining legs on the cheap score; the winner must then also not lose on a FULL
// rest-of-day decode (mean over the merged worlds) before it is offered for adoption.
func (c *CSA) liveImprove(st State, seq []Leg, t0 int32, rng *rand.Rand) ([]Leg, float64, float64, float64, float64) {
	fullCur, _, _ := c.liveScore(st, nil, seq, 0, t0, false)
	curFins := append([]int32(nil), liveFins...)
	if !liveMean {
		fullCur = medianI(curFins) // robust to one forecast day's own disruption
	}
	rem := 0
	for i := int32(0); i < int32(N); i++ {
		if !st.Vis.Has(i) {
			rem++
		}
	}
	rate := (fullCur - float64(st.A)) / float64(max(rem, 1)) // seconds per remaining station, from this plan
	best := append([]Leg(nil), seq...)
	bC, bs := c.liveCheap(st, make([][]State, len(liveW)), best, 0, rate, true)
	baseC := bC
	deadline := time.Now().Add(time.Duration(liveMs) * time.Millisecond)
	for it := 0; time.Now().Before(deadline) && len(best) > 1 && it < envInt("LIVE_ITERS", 400); it++ {
		cand := append([]Leg(nil), best...)
		n := len(cand)
		win := min(n, liveWin)
		i0 := 0
		switch rng.Intn(envInt("LIVE_NMOVES", 6)) {
		case 6: // swap two adjacent blocks of 1-3 legs
			i := rng.Intn(win)
			l1, l2 := 1+rng.Intn(3), 1+rng.Intn(3)
			if i+l1+l2 > n {
				continue
			}
			blk := append(append([]Leg(nil), cand[i+l1:i+l1+l2]...), cand[i:i+l1]...)
			copy(cand[i:], blk)
			i0 = i
		case 7: // swap in a different line between the same two stations
			i := rng.Intn(win)
			r := int16(rng.Intn(len(routes)))
			L := cand[i]
			found := false
			for _, d := range []int8{0, 1} {
				if nl := (Leg{r, d, L.From, L.To}); r != L.Route && canon(nl).OK {
					cand[i], found = nl, true
					break
				}
			}
			if !found {
				continue
			}
			i0 = i
		case 0, 1:
			i := rng.Intn(win)
			l := min(1+rng.Intn(4), n-i)
			blk := append([]Leg(nil), cand[i:i+l]...)
			rest := append(append([]Leg(nil), cand[:i]...), cand[i+l:]...)
			j := clampI(i+rng.Intn(25)-12, 0, len(rest))
			cand = append(append(append([]Leg(nil), rest[:j]...), blk...), rest[j:]...)
			i0 = min(i, j)
		case 2:
			i, j := rng.Intn(win), rng.Intn(win)
			cand[i], cand[j] = cand[j], cand[i]
			i0 = min(i, j)
		case 3:
			i := rng.Intn(win)
			f := flip(cand[i])
			if !canon(f).OK {
				continue
			}
			cand[i], i0 = f, i
		case 4:
			i := rng.Intn(win)
			j := clampI(i+1+rng.Intn(4), 0, n-1)
			ok := j > i
			for k := i; ok && k <= j; k++ {
				ok = canon(flip(cand[k])).OK
			}
			if !ok {
				continue
			}
			reverseFlip(cand, i, j)
			i0 = i
		case 5:
			if liveNoSkip {
				continue
			}
			i := rng.Intn(win)
			cand = append(cand[:i:i], cand[i+1:]...)
			i0 = i
		}
		if liveKeepSet && !sameWindowSet(best, cand) {
			continue // the cheap score only compares orders of the SAME legs inside its window
		}
		if i0 >= min(liveM, len(cand)) || i0 >= len(bs[0]) {
			continue // change lies beyond the scored window: cannot be judged cheaply
		}
		if sc, _ := c.liveCheap(st, bs, cand, i0, rate, false); sc < bC {
			_, ns := c.liveCheap(st, bs, cand, i0, rate, true)
			best, bC, bs = cand, sc, ns
		}
	}
	fullBest := fullCur
	liveWins = 0
	if !sameLegs(best, seq) {
		fullBest, _, _ = c.liveScore(st, nil, best, 0, t0, false)
		if !liveMean {
			fullBest = medianI(liveFins)
		}
		for i, f := range liveFins {
			if f < curFins[i]-liveMargin/2 {
				liveWins++
			}
		}
	}
	use(wMain)
	return best, baseC - bC, fullCur, fullBest, rate
}

var liveMean = os.Getenv("LIVE_MEAN") != ""
var liveKeepSet = os.Getenv("LIVE_FREESET") == ""

func medianI(v []int32) float64 {
	x := append([]int32(nil), v...)
	sort.Slice(x, func(a, b int) bool { return x[a] < x[b] })
	if len(x) == 0 {
		return float64(INF)
	}
	return float64(x[len(x)/2])
}

// same unordered station pairs among the first liveM legs (order, direction and line may differ)
func sameWindowSet(a, b []Leg) bool {
	m := min(liveM, len(a))
	if len(b) < m {
		return false
	}
	cnt := map[[2]int32]int{}
	key := func(L Leg) [2]int32 {
		if L.From < L.To {
			return [2]int32{L.From, L.To}
		}
		return [2]int32{L.To, L.From}
	}
	for i := 0; i < m; i++ {
		cnt[key(a[i])]++
		cnt[key(b[i])]--
	}
	for _, v := range cnt {
		if v != 0 {
			return false
		}
	}
	return true
}

func sameLegs(a, b []Leg) bool {
	if len(a) != len(b) {
		return false
	}
	for i := range a {
		if a[i] != b[i] {
			return false
		}
	}
	return true
}

func (c *CSA) evalLive(st State, seq []Leg, t0 int32, lambda float64, log *[]Action) (int32, []Leg, State) {
	if segRT == nil {
		initSeg()
	}
	liveCanon(seq)
	nf := len(liveFutures())
	liveW, liveAt = make([]*World, nf), make([]int32, nf)
	rng := rand.New(rand.NewSource(int64(envInt("LIVE_SEED", 1))))
	pro := liveMode != "reactive"
	var done []Leg
	rem := append([]Leg(nil), seq...)
	var promised []int32 // world-0 clock after each remaining leg, as of the last (re)plan

	setExp := func(s State, plan []Leg) {
		liveEnsure(s.A, false)
		use(liveW[0])
		var ss []State
		f := c.liveRun(s, plan, t0, &ss)
		promised = promised[:0]
		for i := 1; i < len(ss); i++ {
			promised = append(promised, ss[i].A)
		}
		promised = append(promised, f)
		use(wMain)
	}
	// live check of the next connection(s): run the next 2 legs in the live window (world 0).
	// fail  = the runner would end them > LIVE_LAG s later than the plan promised;
	// tight = with LIVE_TIGHT s more per transfer they would end > 2 min later (margin under LIVE_TIGHT).
	check := func(s State, plan []Leg, prom []int32) (bool, bool) {
		if len(plan) == 0 {
			return false, false
		}
		liveEnsure(s.A, false)
		use(liveW[0])
		defer use(wMain)
		nx := min(2, len(plan))
		run := func() int32 {
			x := s
			if x.B < x.A {
				x.B = x.A
			}
			for k := 0; k < nx; k++ {
				c.execLeg(&x, plan[k], nil, false)
			}
			return x.A
		}
		a := run()
		fail := len(prom) >= nx && a-prom[nx-1] > liveLag
		tight := false
		if liveTight > 0 && !fail {
			CHG += liveTight
			tight = run()-a > 120
			CHG -= liveTight
		}
		return fail, tight
	}
	replan := func(s State, plan []Leg, why string) ([]Leg, bool) {
		liveEnsure(s.A, true)
		nReplans++
		cand, gain, fCur, fNew, rate := c.liveImprove(s, plan, t0, rng)
		ok := gain > float64(liveMargin) && fNew <= fCur-float64(liveMargin) && !sameLegs(cand, plan) &&
			float64(liveWins) >= liveAgree*float64(len(liveW))
		if liveVerbose {
			v := "keep"
			if ok {
				v = "ADOPT"
			}
			fmt.Printf("  LIVE %s %-6s %s: cheap gain %.0fs (rate %.0f s/stn), full %s -> %s, better in %d/%d worlds, %d legs\n", clock(s.A), why, v, gain, rate, clock(int32(fCur)), clock(int32(fNew)), liveWins, len(liveW), len(cand))
		}
		if ok {
			nAdopt++
			return cand, true
		}
		return plan, false
	}

	setExp(st, rem)
	for len(rem) > 0 && st.NVis < N {
		if pro {
			fail, tg := check(st, rem, promised)
			if fail || tg {
				why := "fail"
				if tg {
					why, nTightTrig = "tight", nTightTrig+1
				}
				var ad bool
				if rem, ad = replan(st, rem, why); ad || fail {
					setExp(st, rem)
				}
			}
		}
		L := rem[0]
		rem = rem[1:]
		pL := INF // what the current plan promised for the end of this leg
		if len(promised) > 0 {
			pL, promised = promised[0], promised[1:]
		}
		before := st.NVis
		s2 := st
		var lg []Action
		ok := c.execLeg(&s2, L, &lg, false)
		alighted := false
		if pro && ok && liveRideEvery > 0 && len(lg) > 0 && lg[len(lg)-1].Kind == "ride" {
			// watching from the train: every LIVE_RIDE_EVERY s, look at the live window again
			a := lg[len(lg)-1]
			t := &trips[a.Trip]
			pre := st
			pre.applyPath(lg[:len(lg)-1], nil)
			lc := pre.A
			for k := a.BPos + 1; k < a.APos; k++ {
				if t.Arr[k]-lc < liveRideEvery {
					continue
				}
				lc = t.Arr[k]
				sk := pre
				sk.ride(a.Trip, a.BPos, k, nil)
				part := Leg{t.Route, t.Dir, t.Stops[k], t.Stops[a.APos]}
				liveEnsure(sk.A, false)
				use(liveW[0])
				okp := canon(part).OK
				use(wMain)
				if !okp {
					continue
				}
				plan2 := append([]Leg{part}, rem...)
				prom2 := append([]int32{pL}, promised...)
				fail, tg := check(sk, plan2, prom2)
				if !fail && !tg {
					continue
				}
				nRideTrig++
				why := "ride"
				if tg {
					why, nTightTrig = "rideT", nTightTrig+1
				}
				np, adopted := replan(sk, plan2, why)
				if adopted && np[0] != part {
					st = pre // get off here and follow the new plan
					if log != nil {
						*log = append(*log, lg[:len(lg)-1]...)
					}
					st.ride(a.Trip, a.BPos, k, log)
					if st.NVis > before {
						done = append(done, L)
					}
					rem = np
					alighted = true
					nRideAdopt++
					setExp(st, rem)
					break
				}
				if adopted || fail {
					if adopted {
						rem = np[1:]
					}
					setExp(sk, append([]Leg{part}, rem...))
					if len(promised) > 0 {
						promised = promised[1:]
					}
				}
			}
		}
		if !alighted {
			st = s2
			if log != nil {
				*log = append(*log, lg...)
			}
			if ok && st.NVis > before {
				done = append(done, L)
			}
			if !pro && len(rem) > 0 && st.NVis < N {
				// reactive: compare where you are with what the plan promised for the end of this leg
				if pL < INF && st.A-pL > liveLag {
					rem, _ = replan(st, rem, "late")
					setExp(st, rem)
				}
			}
		}
		if st.A > t0+40*3600 {
			return INF, done, st
		}
	}
	liveW = nil
	return c.complete(st, t0, lambda, log, done)
}


// one process, many replay days: rigid vs each LIVE mode, per day
func liveBatch(seq []Leg, t0 int32) {
	c := newCSA()
	tests := wFore[1+livePoolN:]
	modes := strings.Split(os.Getenv("LIVE_MODES"), ",")
	if os.Getenv("LIVE_MODES") == "" {
		modes = []string{"proactive", "reactive"}
	}
	fmt.Printf("pool %v | modes %v | H=%d lag=%d margin=%d tight=%d M=%d ms=%d ride=%d\n", foreNames[1:1+livePoolN], modes,
		liveH, liveLag, liveMargin, liveTight, liveM, liveMs, liveRideEvery)
	for _, w := range tests {
		wMain = w
		use(w)
		rs := resolveDirs(seq)
		st0 := State{A: t0, B: t0, LT: -1, Vis: w.pre}
		for i := int32(0); i < int32(N); i++ {
			if w.pre.Has(i) {
				st0.NVis++
			}
		}
		if len(rs) > 0 {
			st0.S = rs[0].From
		}
		el := func(tm int32, fs State) string {
			if tm >= INF || fs.NVis < N {
				return "INCOMPLETE"
			}
			return dur(fs.Finish - fs.FirstDep)
		}
		xExec = false
		tm, _, fs := c.evalFrom(st0, rs, t0, 600, nil, nil)
		xExec = true
		line := fmt.Sprintf("DAY %s rigid %s", w.name, el(tm, fs))
		// explicit plan: the route decoded on the published timetable (old executor), every ride a leg
		saveMain := wMain
		exp := c.expandLegs(wStatic, startState(wStatic, seq, t0), seq, t0, false)
		wMain = saveMain
		use(w)
		ers := resolveDirs(exp)
		est0 := startState(w, ers, t0)
		tmx, _, fsx := c.evalFrom(est0, ers, t0, 600, nil, nil)
		line += fmt.Sprintf(" | rigidX %s", el(tmx, fsx))
		for _, m := range modes {
			if m == "polish" {
				if swAlts == nil {
					saveM := wMain
					swAlts = swPrep(seq, t0)
					wMain = saveM
				}
				use(w)
				xExec = false
				prs := resolveDirs(swPolished)
				tm, _, fs := c.evalFrom(startState(w, prs, t0), prs, t0, 600, nil, nil)
				xExec = true
				line += fmt.Sprintf(" | polish %s", el(tm, fs))
				continue
			}
			if m == "patched" || m == "switch" {
				var alts map[int][][]Leg
				if m == "switch" {
					if swAlts == nil {
						saveM := wMain
						swAlts = swPrep(seq, t0)
						wMain = saveM
						use(w)
					}
					alts = swAlts
				}
				saveM := wMain
				groups, _ := c.expandGroups(wStatic, startState(wStatic, seq, t0), seq, t0)
				wMain = saveM
				use(w)
				nPickG, nPickP, nPickAlt, nSame = 0, 0, 0, 0
				l0 := liveLeak
				t := time.Now()
				tm, fs := c.evalSwitch(startState(w, seq, t0), seq, groups, alts, t0)
				line += fmt.Sprintf(" | %s %s (greedy %d planned %d alt %d same %d, %.0fs, leak %d)", m, el(tm, fs), nPickG, nPickP, nPickAlt, nSame, time.Since(t).Seconds(), liveLeak-l0)
				continue
			}
			if m == "resolve" {
				nRS, nRSAdopt, nRSAlight, nRSChecks = 0, 0, 0, 0
				rsFGain, rsRGain = 0, 0
				l0 := liveLeak
				t := time.Now()
				use(w)
				tm, fs := c.evalResolve(est0, ers, t0)
				if fs.NVis < N || tm >= INF {
					line += fmt.Sprintf(" [stuck: %d/%d stations at %s]", fs.NVis, N, clock(fs.A))
				}
				line += fmt.Sprintf(" | resolve %s (checks %d solves %d adopt %d alight %d, %.0fs, leak %d) gains forecast %.0fm realized %.0fm", el(tm, fs), nRSChecks, nRS, nRSAdopt, nRSAlight, time.Since(t).Seconds(), liveLeak-l0, rsFGain/60, rsRGain/60)
				continue
			}
			liveMode = m
			nReplans, nAdopt, nRideTrig, nTightTrig, nRideAdopt = 0, 0, 0, 0, 0
			t := time.Now()
			use(w)
			tm, _, fs := c.evalLive(st0, rs, t0, 600, nil)
			line += fmt.Sprintf(" | %s %s (replans %d adopt %d alight %d, %.0fs)", m, el(tm, fs), nReplans, nAdopt, nRideAdopt, time.Since(t).Seconds())
		}
		fmt.Println(line + fmt.Sprintf(" leak=%d", liveLeak))
	}
}

// =====================================================================================================
// MONOTONE REPLAY (rp2, step 1)
//
// The bug: a route is a list of legs. Between legs the old executor (execLeg) relocates to the next
// leg's start by the FASTEST path, which can ride different trains through different stations. Arrive a
// bit earlier and that path can change, the visited set changes, later legs are skipped (or ridden for
// nothing) and the run can get SLOWER (Nov 25: 21:25:52 at -chg 120 but 25:59:55 at -chg 30).
//
// The fix has two parts:
//  (a) expandLegs: decode the route once (on the published timetable when it is loaded) and write every
//      ride out as its own explicit leg. Connector rides become legs, so nothing is left to "fastest path".
//  (b) execLegX (XEXEC, default on): executes explicit legs literally.
//      - Getting to a leg's start: walk if there is a footpath. A fastest-path ride is used only when there
//        is no footpath, or when it beats the walk by more than X_SLACK s (default 240).
//      - A leg that adds no new station is skipped only if walking straight to the NEXT leg's start is no
//        later than riding it (otherwise it is the connector the plan used, and it is ridden).
//      - Boarding is unchanged: same train if already aboard, else the first train of the leg's route, or
//        any other train covering the still-needed stops that arrives sooner.
//  With literal execution, arriving earlier can only catch the same or an earlier train at each leg.
// =====================================================================================================
var xExec = os.Getenv("XEXEC") != "0"
var xSlack = int32(envInt("X_SLACK", 60))
var xWait = int32(envInt("X_WAIT", 1800)) // a planned train more than this far away = the leg is broken today: skip it

// one plan step: leg i of seq (the next leg is used by the skip rule)
func (c *CSA) step(st *State, seq []Leg, i int, log *[]Action) bool {
	if !xExec {
		return c.execLeg(st, seq[i], log, false)
	}
	var nx *Leg
	if i+1 < len(seq) {
		nx = &seq[i+1]
	}
	return c.execLegX(st, seq[i], nx, log)
}

// footpath duration a->b in the current world (-1 if none, 0 if same station)
func footDur(a, b int32) int32 {
	if a == b {
		return 0
	}
	for _, f := range foot[a] {
		if f.To == b {
			return f.Dur
		}
	}
	return -1
}

func (c *CSA) execLegX(st *State, L Leg, next *Leg, log *[]Action) bool {
	cn := canon(L)
	if !cn.OK {
		return false
	}
	want := cn.Bits
	if pb, ok := planStops[L]; ok {
		for i := range want {
			want[i] |= pb[i]
		}
	}
	if want.SubsetOf(&st.Vis) {
		if next == nil {
			return true
		}
		// adds nothing: skip it only if walking straight to the next leg's start is no later than riding it
		wd := footDur(st.S, next.From)
		if wd < 0 {
			return c.doLegX(st, L, log)
		}
		wb := st.A + wd
		if wd == 0 {
			wb = st.B
		}
		s2 := *st
		if !c.doLegX(&s2, L, nil) {
			return true // cannot ride it anyway
		}
		rd := footDur(s2.S, next.From)
		rb := INF
		if rd == 0 {
			rb = s2.B
		} else if rd > 0 {
			rb = s2.A + rd
		}
		if wb <= rb {
			return true
		}
		return c.doLegX(st, L, log)
	}
	return c.doLegX(st, L, log)
}

// relocate to L.From (walk preferred) and ride L
func (c *CSA) doLegX(st *State, L Leg, log *[]Action) bool {
	if st.S != L.From {
		wd := footDur(st.S, L.From)
		walkB := INF
		if wd > 0 {
			walkB = st.A + wd
		}
		csaB := INF
		if wd < 0 || wd > xSlack {
			c.run(st, L.From, st.A+4*3600)
			csaB = c.Brd(L.From)
		}
		if walkB < INF && walkB <= csaB+xSlack {
			m := haversine(stations[st.S], stations[L.From])
			st.applyPath([]Action{{Kind: "walk", From: st.S, To: L.From, T0: st.A, T1: walkB, Meters: m}}, log)
		} else if csaB < INF {
			pth := c.path(L.From)
			if pth == nil {
				return false
			}
			st.applyPath(pth, log)
		} else {
			return false
		}
	}
	cn := canon(L)
	if st.LT >= 0 {
		t := &trips[st.LT]
		if t.Route == L.Route && t.Dir == L.Dir && t.Stops[st.LTPos] == L.From {
			for q := st.LTPos + 1; int(q) < len(t.Stops); q++ {
				if t.Stops[q] == L.To {
					st.ride(st.LT, st.LTPos, q, log)
					return true
				}
			}
		}
	}
	b := st.B
	if st.FirstDep == 0 {
		b = st.A
	}
	// the stops this leg must make: the stops of the ride as PLANNED (recorded at expansion), plus this
	// world's typical pattern; a train that skips any still-needed one is not taken while another is available
	want := cn.Bits
	if pb, ok := planStops[L]; ok {
		for i := range want {
			want[i] |= pb[i]
		}
	}
	var need Bits
	for i := range need {
		need[i] = want[i] &^ st.Vis[i]
	}
	ti, p, q := int32(-1), int16(0), int16(0)
	bestArr := INF
	for _, k := range keysAt[L.From] {
		d := depsByK[k]
		i := sort.Search(len(d), func(i int) bool { return d[i].Dep >= b })
		for n := 0; i < len(d) && n < 12 && d[i].Dep < bestArr; i, n = i+1, n+1 {
			t := &trips[d[i].Trip]
			var got Bits
			for qq := d[i].Pos; int(qq) < len(t.Stops); qq++ {
				got.Set(t.Stops[qq])
				if t.Arr[qq] >= bestArr {
					break
				}
				if t.Stops[qq] == L.To {
					if need.SubsetOf(&got) {
						ti, p, q, bestArr = d[i].Trip, d[i].Pos, qq, t.Arr[qq]
					}
					break
				}
			}
		}
	}
	if ti < 0 {
		ti, p, q = findTrip(L, b, 60) // nothing covers every needed stop: first train of the leg's route
	}
	if ti < 0 || trips[ti].Dep[p]-b > xWait {
		return false
	}
	st.ride(ti, p, q, log)
	return true
}

var planStops = map[Leg]Bits{} // leg -> stops of the planned ride(s), filled by expandLegs

// expandLegs: decode seq from state st in world w and return every ride as an explicit leg.
// useX=false decodes with the old fastest-path executor (first expansion of a hand/RSA route).
func (c *CSA) expandLegs(w *World, st State, seq []Leg, t0 int32, useX bool) []Leg {
	old, oldNC := xExec, noComplete
	xExec, noComplete = useX, false
	use(w)
	rs := resolveDirs(seq)
	var lg []Action
	c.evalFrom(st, rs, t0, 600, &lg, nil)
	var out []Leg
	for _, a := range lg {
		if a.Kind == "ride" {
			t := &trips[a.Trip]
			L := Leg{t.Route, t.Dir, a.From, a.To}
			b := planStops[L]
			for k := a.BPos; k <= a.APos; k++ {
				b.Set(t.Stops[k])
			}
			planStops[L] = b
			out = append(out, L)
		}
	}
	xExec, noComplete = old, oldNC
	use(wMain)
	return out
}

func startState(w *World, seq []Leg, t0 int32) State {
	st := State{A: t0, B: t0, LT: -1, Vis: w.pre}
	for i := int32(0); i < int32(N); i++ {
		if w.pre.Has(i) {
			st.NVis++
		}
	}
	if len(seq) > 0 {
		st.S = seq[0].From
	}
	return st
}

// MONO_TEST: rigid replays with start shifts x change times x executor configs, one line each
func monoTest(seq []Leg, t0 int32) {
	c := newCSA()
	tests := wFore[1+livePoolN:]
	shifts := []int32{-300, -120, 0}
	chgs := []int32{120, 60, 30}
	ec := int32(envInt("EXPAND_CHG", 30))
	saveC := CHG
	CHG = ec
	stT := startState(wStatic, seq, t0)
	xExec = false
	exp := c.expandLegs(wStatic, stT, seq, t0, false)
	CHG = saveC
	fmt.Printf("expanded %d legs -> %d explicit legs on the timetable at chg %d\n", len(seq), len(exp), ec)
	if f := os.Getenv("EXPAND_OUT"); f != "" {
		writeLegs(f, exp, t0)
	}
	type cfg struct {
		name string
		legs []Leg
		x    bool
	}
	cfgs := []cfg{{"raw+old", seq, false}, {"exp+old", exp, false}, {"exp+new", exp, true}, {"patched", seq, false}}
	if m := os.Getenv("MONO_CFGS"); m != "" {
		var keep []cfg
		for _, cf := range cfgs {
			if strings.Contains(m, cf.name) {
				keep = append(keep, cf)
			}
		}
		cfgs = keep
	}
	CHG = ec
	groups, _ := c.expandGroups(wStatic, stT, seq, t0)
	CHG = saveC
	for _, w := range tests {
		wMain = w
		for _, cf := range cfgs {
			xExec = cf.x
			for _, ch := range chgs {
				CHG = ch
				for _, sh := range shifts {
					use(w)
					rs := resolveDirs(cf.legs)
					st0 := startState(w, rs, t0+sh)
					var tm int32
					var fs State
					if cf.name == "patched" {
						st0 = startState(w, seq, t0+sh)
						tm, fs = c.evalSwitch(st0, seq, groups, nil, t0+sh)
					} else {
						tm, _, fs = c.evalFrom(st0, rs, t0+sh, 600, nil, nil)
					}
					fin := int32(-1)
					if tm < INF && fs.NVis == N {
						fin = fs.Finish
					}
					fmt.Printf("MONO %s %s chg=%d shift=%d fin=%d el=%d\n", w.name, cf.name, ch, sh, fin, fin-fs.FirstDep)
				}
			}
		}
	}
	CHG = saveC
}

// =====================================================================================================
// PROACTIVE FULL RE-SOLVE (rp2, step 2): LIVE_MODES=resolve
//
// The runner replays the real day wMain and always holds a plan = explicit legs for the rest of the day.
// Information limit: at clock `now` the runner plans only in merged worlds from buildLive (real-day trains
// that left their first stop before now+LIVE_H, cut and projected at now+LIVE_H; beyond that, OTHER recorded
// clean days from LIVE_POOL). The replayed day is never used beyond the window; buildLive audits it (leak).
//
// Trigger (at every leg boundary, and at stops while riding every RS_RIDE_EVERY s):
//   fail  = the next 2 legs end > RS_FAIL s later (world 0) than the plan promised at the last solve
//   tight = with RS_TIGHT s more per change they end > 2 min later (connection margin < ~RS_TIGHT s)
//   slip  = the world-0 forecast finish slipped > RS_SLIP s since the last solve
// Re-solve: simulated annealing (rsaMutate-style moves) over the WHOLE remaining plan from the runner's
// exact state (position, clock, visited set, current train), RS_MS ms. Score = mean finish over the K
// merged worlds + RS_WORST % of (worst - mean). Adopt only if it beats the current plan by > RS_ADOPT s.
// The adopted plan is re-expanded into explicit legs (in world 0) so the runner again holds explicit legs.
// =====================================================================================================
var rsMs = envInt("RS_MS", 10000)
var rsMax = envInt("RS_MAX", 15)
var rsAdopt = float64(envInt("RS_ADOPT", 60))
var rsWorst = float64(envInt("RS_WORST", 25)) / 100
var rsFail = int32(envInt("RS_FAIL", 120))
var rsTight = int32(envInt("RS_TIGHT", 90))
var rsSlip = int32(envInt("RS_SLIP", 180))
var rsRideEvery = int32(envInt("RS_RIDE_EVERY", 180))
var rsCool = int32(envInt("RS_COOL", 900)) // tight-only triggers at most once per this many sim seconds
var rsVerbose = os.Getenv("RS_V") != ""
var rsRegret = os.Getenv("RS_OBJ") == "regret" // score = worst per-world change vs the plan held at solve start
var rsBase []int32
var rsWorlds []*World                                      // worlds a re-solve scores on (nil = liveW)
var rsNPert = envInt("RS_NPERT", 0)                        // perturbed copies of forecast world 0 (robust scoring)
var rsSD = float64(envInt("RS_SD", 0)) / 100               // score = mean + RS_SD% x SD over the copies
var rsMaxDelay = int32(envInt("RS_DELAY", 240))            // per-trip random delay beyond the live window, 0..this s
var rsFGain, rsRGain float64                               // per day: summed forecast vs realized gains of adoptions

// perturbWorld: a copy of merged world w where every stop time at/after E is pushed back by a random delay
// (per line 0..RS_DELAY/2 plus per trip 0..RS_DELAY/2, fixed seed): plans that rely on knife-edge
// connections beyond the live window stop looking good.
func perturbWorld(w *World, now, E int32, seed int64) *World {
	rng := rand.New(rand.NewSource(seed))
	line := make([]int32, len(routes))
	for i := range line {
		line[i] = int32(rng.Intn(int(rsMaxDelay/2) + 1))
	}
	nw := &World{foot: w.foot, footM: w.footM, pre: w.pre, name: w.name + "~"}
	nw.trips = make([]Trip, len(w.trips))
	for i := range w.trips {
		t := &w.trips[i]
		if len(t.Stops) < 2 || t.Arr[len(t.Arr)-1] < E {
			nw.trips[i] = *t
			continue
		}
		d := line[t.Route] + int32(rng.Intn(int(rsMaxDelay/2)+1))
		nt := Trip{Route: t.Route, Dir: t.Dir, ID: t.ID, Off: t.Off, Stops: t.Stops,
			Arr: append([]int32(nil), t.Arr...), Dep: append([]int32(nil), t.Dep...)}
		for k := range nt.Stops {
			if nt.Arr[k] >= E {
				nt.Arr[k] += d
			}
			if nt.Dep[k] >= E {
				nt.Dep[k] += d
			}
		}
		nw.trips[i] = nt
	}
	finishLive(nw, now, E, len(nw.trips), &World{})
	return nw
}
var nRS, nRSAdopt, nRSAlight, nRSChecks int

// mutation for the re-solve: rsaMutate's moves, but stop patterns from the timetable (never the replayed day)
// and no start-time shift; moves are concentrated on the next RS_NEAR legs
func resolveMutate(seq []Leg, rng *rand.Rand) []Leg {
	n := len(seq)
	near := envInt("RS_NEAR", 40)
	wt := make([]float64, n)
	for i := range wt {
		if i < near {
			wt[i] = 20
		}
	}
	save := wMain
	wMain = wStatic // rsaMutate reads stop patterns from wMain: point it at the timetable (no real-day info)
	defer func() { wMain = save; use(wMain) }()
	for tries := 0; tries < 5; tries++ {
		s, t := rsaMutate(seq, 7200, wt, rng)
		if t == 7200 && !sameLegs(s, seq) {
			return s
		}
	}
	return seq
}

type rsEval struct {
	complete bool
	score    float64
	fins  []int32
	sts   [][]State // per world: state before each leg
}

// score plan from state st over all merged worlds, re-using prefix states of `base` up to the first difference
func (c *CSA) rsScore(st State, plan []Leg, t0 int32, base *rsEval, baseLegs []Leg) rsEval {
	d := 0
	if base != nil {
		for d < len(plan) && d < len(baseLegs) && plan[d] == baseLegs[d] {
			d++
		}
		for _, x := range base.sts { // a world's run can stop early (hopeless): fewer saved states
			if d >= len(x) {
				d = len(x) - 1
			}
		}
		if d < 0 {
			d = 0
		}
	}
	var r rsEval
	var sum int64
	var worst int32
	ws := rsWorlds
	if ws == nil {
		ws = liveW
	}
	r.complete = true
	for w := range ws {
		use(ws[w])
		start := st
		ss := make([]State, 0, len(plan))
		if base != nil && d > 0 {
			start = base.sts[w][d]
			ss = append(ss, base.sts[w][:d]...)
		}
		f := c.liveRun(start, plan[d:], t0, &ss)
		if f >= t0+40*3600 {
			r.complete = false // this copy does not cover every station (liveRun's hopeless-run marker)
		}
		r.fins = append(r.fins, f)
		r.sts = append(r.sts, ss)
		sum += int64(f)
		if f > worst {
			worst = f
		}
	}
	use(wMain)
	mean := float64(sum) / float64(len(ws))
	r.score = mean + rsWorst*(float64(worst)-mean)
	if rsSD > 0 {
		var v float64
		for _, f := range r.fins {
			v += (float64(f) - mean) * (float64(f) - mean)
		}
		r.score = mean + rsSD*math.Sqrt(v/float64(len(ws)))
	}
	if rsRegret && len(rsBase) == len(r.fins) {
		// regret objective: a new plan must be better in EVERY forecast world; ties broken by the mean change
		mx, sm := math.Inf(-1), 0.0
		for w, f := range r.fins {
			d := float64(f - rsBase[w])
			sm += d
			mx = math.Max(mx, d)
		}
		r.score = mx + 0.1*sm/float64(len(r.fins))
	}
	return r
}

// full re-solve from state st; returns (plan, adopted)
func (c *CSA) resolveFrom(st State, plan []Leg, t0 int32, rng *rand.Rand, why string) ([]Leg, bool) {
	liveEnsure(st.A, true)
	liveCanon(plan)
	nRS++
	rsWorlds = nil
	if rsNPert > 0 {
		rsWorlds = []*World{liveW[0]}
		for k := 0; k < rsNPert; k++ {
			rsWorlds = append(rsWorlds, perturbWorld(liveW[0], st.A, st.A+liveH, int64(st.A)*31+int64(k)))
		}
		defer func() { rsWorlds = nil }()
	}
	cur := append([]Leg(nil), plan...)
	rsBase = nil
	ce := c.rsScore(st, cur, t0, nil, nil)
	if rsRegret {
		rsBase = append([]int32(nil), ce.fins...)
		ce = c.rsScore(st, cur, t0, nil, nil)
	}
	start := ce.score
	best, be := cur, ce
	T0, T1 := 600.0, 20.0
	t := time.Now()
	dl := time.Duration(rsMs) * time.Millisecond
	it := 0
	for ; time.Since(t) < dl; it++ {
		frac := float64(time.Since(t)) / float64(dl)
		T := T0 * math.Pow(T1/T0, frac)
		cand := resolveMutate(cur, rng)
		use(wMain)
		if sameLegs(cand, cur) {
			if len(cur) < 4 {
				break
			}
			continue
		}
		e := c.rsScore(st, cand, t0, &ce, cur)
		if e.score < ce.score || rng.Float64() < math.Exp((ce.score-e.score)/T) {
			cur, ce = cand, e
			if ce.score < be.score {
				best, be = cur, ce
			}
		}
	}
	adopted := false
	out := plan
	if be.score < start-rsAdopt && be.complete {
		// re-expand the winner into explicit legs in world 0 and keep whichever version scores better
		use(liveW[0])
		var lg []Action
		s := st
		if s.B < s.A {
			s.B = s.A
		}
		noC := noComplete
		noComplete = false
		x := s
		for i := range best {
			if x.NVis == N {
				break
			}
			c.step(&x, best, i, &lg)
		}
		c.complete(x, t0, 600, &lg, nil)
		noComplete = noC
		var ex []Leg
		for _, a := range lg {
			if a.Kind == "ride" {
				tr := &trips[a.Trip]
				L := Leg{tr.Route, tr.Dir, a.From, a.To}
				b := planStops[L]
				for k := a.BPos; k <= a.APos; k++ {
					b.Set(tr.Stops[k])
				}
				planStops[L] = b
				ex = append(ex, L)
			}
		}
		use(wMain)
		out = best
		if len(ex) > 0 {
			if xe := c.rsScore(st, ex, t0, nil, nil); xe.complete && xe.score <= be.score+30 {
				out = ex
			}
		}
		adopted = true
		nRSAdopt++
		// calibration log (measurement only, never used for decisions): what the forecast promised vs what
		// the old and new plans would really give on the replayed day from here, with no further re-plans
		use(wMain)
		ro := c.liveRun(st, plan, t0, nil)
		rn := c.liveRun(st, out, t0, nil)
		fg := start - be.score
		rsFGain += fg
		rsRGain += float64(ro - rn)
		fmt.Printf("CAL %s %s forecast gain %.0fs realized gain %ds (old %s new %s)\n", wMain.name, clock(st.A), fg, ro-rn, clock(ro), clock(rn))
	}
	if rsVerbose {
		v := "keep"
		if adopted {
			v = "ADOPT"
		}
		fmt.Printf("  RS %s %-5s %s: forecast %s -> %s (%d iters), fins %v\n", clock(st.A), why, v, clock(int32(start)), clock(int32(be.score)), it, be.fins)
	}
	return out, adopted
}

func (c *CSA) evalResolve(st State, plan []Leg, t0 int32) (int32, State) {
	if segRT == nil {
		initSeg()
	}
	liveCanon(plan)
	nf := len(liveFutures())
	liveW, liveAt = make([]*World, nf), make([]int32, nf)
	rng := rand.New(rand.NewSource(int64(envInt("LIVE_SEED", 1))))
	rem := append([]Leg(nil), plan...)
	var promised []int32 // world-0 clock after each leg of rem, as of the last solve
	var lastF int32
	lastSolve := int32(-1 << 30)
	tightDone := -1 // index (in legs executed) of the last tight trigger, so one connection triggers once

	fore := func(s State, p []Leg) (int32, []State) {
		liveEnsure(s.A, false)
		use(liveW[0])
		var ss []State
		f := c.liveRun(s, p, t0, &ss)
		use(wMain)
		return f, ss
	}
	setBase := func(s State, p []Leg) {
		f, ss := fore(s, p)
		promised = promised[:0]
		for i := 1; i < len(ss); i++ {
			promised = append(promised, ss[i].A)
		}
		lastF = f
	}
	// returns trigger reason ("" = none)
	trigger := func(s State, p []Leg, prom []int32, legNo int) string {
		if len(p) == 0 || nRS >= rsMax {
			return ""
		}
		nRSChecks++
		f, ss := fore(s, p)
		nx := min(2, len(p))
		if f-lastF > rsSlip {
			return "slip"
		}
		if len(ss) > nx && len(prom) >= nx && ss[nx].A-prom[nx-1] > rsFail {
			return "fail"
		}
		if rsTight > 0 && legNo != tightDone && s.A-lastSolve > rsCool {
			liveEnsure(s.A, false)
			use(liveW[0])
			run := func() int32 {
				x := s
				if x.B < x.A {
					x.B = x.A
				}
				for k := 0; k < nx; k++ {
					c.step(&x, p, k, nil)
				}
				return x.A
			}
			a := run()
			CHG += rsTight
			b := run()
			CHG -= rsTight
			use(wMain)
			if b-a > 120 {
				tightDone = legNo
				return "tight"
			}
		}
		return ""
	}
	setBase(st, rem)
	legNo := 0
	for len(rem) > 0 && st.NVis < N {
		if why := trigger(st, rem, promised, legNo); why != "" {
			var ad bool
			rem, ad = c.resolveFrom(st, rem, t0, rng, why)
			lastSolve = st.A
			_ = ad
			setBase(st, rem)
		}
		// execute the next leg on the real day
		s2 := st
		var lg []Action
		use(wMain)
		ok := c.step(&s2, rem, 0, &lg)
		L := rem[0]
		next := rem[1:]
		pL := promised
		if len(pL) > 0 {
			pL = pL[1:]
		}
		alighted := false
		if ok && rsRideEvery >= 0 && len(lg) > 0 && lg[len(lg)-1].Kind == "ride" && nRS < rsMax {
			a := lg[len(lg)-1]
			t := &trips[a.Trip]
			pre := st
			pre.applyPath(lg[:len(lg)-1], nil)
			lc := pre.A
			for k := a.BPos + 1; k < a.APos && nRS < rsMax; k++ {
				if t.Arr[k]-lc < rsRideEvery {
					continue
				}
				lc = t.Arr[k]
				sk := pre
				sk.ride(a.Trip, a.BPos, k, nil)
				part := Leg{t.Route, t.Dir, t.Stops[k], t.Stops[a.APos]}
				if pb, ok := planStops[L]; ok {
					planStops[part] = pb
				}
				plan2 := append([]Leg{part}, next...)
				why := trigger(sk, plan2, promised, legNo)
				if why == "" {
					continue
				}
				np, ad := c.resolveFrom(sk, plan2, t0, rng, "r-"+why)
				lastSolve = sk.A
				if ad && (len(np) == 0 || np[0] != part) {
					st = pre // get off here and follow the new plan
					st.ride(a.Trip, a.BPos, k, nil)
					rem = np
					alighted = true
					nRSAlight++
					setBase(st, rem)
					break
				}
				if ad {
					next = np[1:]
				}
				setBase(sk, append([]Leg{part}, next...))
				if len(promised) > 0 {
					promised = promised[1:]
				}
				pL = promised
			}
		}
		if !alighted {
			st = s2
			rem = next
			promised = pL
		}
		legNo++
		if st.A > t0+40*3600 {
			break
		}
	}
	liveW = nil
	use(wMain)
	tm, _, fs := c.complete(st, t0, 600, nil, nil)
	return tm, fs
}

// =====================================================================================================
// PART A: PATCHED ADAPTIVE REPLAY (LIVE_MODES=patched)
// The old replay (execLeg: fastest way to the next leg, skip legs that add nothing) beats strict literal
// execution on real days but can backfire when the runner arrives earlier. Patch: at every raw leg i the
// runner compares two actions
//   G = greedy (old execLeg for leg i), P = the planned connection (the explicit rides the timetable decode
//   used for leg i, run literally with execLegX)
// by a SHORT lookahead in the world the runner can see (world 0 of buildLive: live window, timetable beyond):
// do the action, then legs i+1..i+LA-1 with the old executor; G is taken only if it ends strictly earlier
// with at least as many stations; otherwise P (ties go to the plan).
// PART B: SWITCH (LIVE_MODES=switch): same, plus precomputed alternative blocks at risky legs (see swPrep).
// =====================================================================================================
var laLegs = envInt("LA_LEGS", 3)
var laPad = int32(envInt("LA_PAD", 60)) // extra seconds per change inside the lookahead only
var nPickG, nPickP, nPickAlt, nSame int

// expandGroups: decode seq with the old executor in world w; group[i] = explicit rides made for raw leg i
// (connector rides + the leg's own ride); tail = rides of the final greedy completion
func (c *CSA) expandGroups(w *World, st State, seq []Leg, t0 int32) ([][]Leg, []Leg) {
	oldX := xExec
	xExec = false
	use(w)
	seq = resolveDirsKeep(seq)
	groups := make([][]Leg, len(seq))
	add := func(lg []Action) []Leg {
		var out []Leg
		for _, a := range lg {
			if a.Kind == "ride" {
				t := &trips[a.Trip]
				L := Leg{t.Route, t.Dir, a.From, a.To}
				b := planStops[L]
				for k := a.BPos; k <= a.APos; k++ {
					b.Set(t.Stops[k])
				}
				planStops[L] = b
				out = append(out, L)
			}
		}
		return out
	}
	for i, L := range seq {
		if st.NVis == N {
			break
		}
		var lg []Action
		c.execLeg(&st, L, &lg, false)
		groups[i] = add(lg)
	}
	var lg []Action
	noC := noComplete
	noComplete = false
	c.complete(st, t0, 600, &lg, nil)
	noComplete = noC
	tail := add(lg)
	xExec = oldX
	use(wMain)
	return groups, tail
}

// run a group of explicit legs literally (execLegX); nxt = first leg after the group (for the skip rule)
func (c *CSA) runGroup(st *State, g []Leg, nxt *Leg, log *[]Action) {
	for k := range g {
		n := nxt
		if k+1 < len(g) {
			n = &g[k+1]
		}
		c.execLegX(st, g[k], n, log)
	}
}

// one candidate action at raw leg i: kind 0 = greedy, 1 = planned group, 2 = alternative block
type swOpt struct {
	kind int
	alt  []Leg // for kind 2: replaces seq[i : i+len(alt)]
}

// apply option o at leg i, then continue with the old executor up to (not incl.) leg `sync`; returns end state
func (c *CSA) swApply(st State, seq []Leg, groups [][]Leg, i, sync int, o swOpt, log *[]Action) State {
	if st.B < st.A {
		st.B = st.A
	}
	j := i + 1
	switch o.kind {
	case 0:
		c.execLeg(&st, seq[i], log, false)
	case 1:
		var nx *Leg
		if i+1 < len(seq) {
			nx = &seq[i+1]
		}
		if len(groups[i]) == 0 {
			c.execLeg(&st, seq[i], log, false) // the timetable decode skipped this leg
		} else {
			c.runGroup(&st, groups[i], nx, log)
		}
	case 2:
		for _, L := range o.alt {
			if st.NVis < N {
				c.execLeg(&st, L, log, false)
			}
		}
		j = i + len(o.alt)
	}
	for ; j < sync && j < len(seq) && st.NVis < N; j++ {
		c.execLeg(&st, seq[j], log, false)
	}
	return st
}

// evalSwitch: the patched replay (alts == nil) or the switch replanner, on the real day wMain
func (c *CSA) evalSwitch(st State, seq []Leg, groups [][]Leg, alts map[int][][]Leg, t0 int32) (int32, State) {
	if segRT == nil {
		initSeg()
	}
	liveCanon(seq)
	nf := len(liveFutures())
	liveW, liveAt = make([]*World, nf), make([]int32, nf)
	use(wMain)
	seq = resolveDirsKeep(seq)
	groups = append([][]Leg(nil), groups...)
	lockUntil := -1 // after a switch, no other switch inside the replaced block
	for i := 0; i < len(seq) && st.NVis < N; {
		opts := []swOpt{{kind: 1}, {kind: 0}}
		if i > lockUntil {
			for _, a := range alts[i] {
				if i+len(a) <= len(seq) {
					opts = append(opts, swOpt{kind: 2, alt: a})
				}
			}
		}
		pick := 0
		// quick check on the real day is NOT allowed (that would use the future); decide in world 0
		liveEnsure(st.A, false)
		use(liveW[0])
		maxLen := laLegs
		for _, o := range opts {
			if o.kind == 2 && len(o.alt) > maxLen {
				maxLen = len(o.alt)
			}
		}
		sync := i + maxLen
		var ends []State
		CHG += laPad // live predictions are optimistic (feed: trains leave ~45-65 s later than predicted)
		for _, o := range opts {
			ends = append(ends, c.swApply(st, seq, groups, i, sync, o, nil))
		}
		CHG -= laPad
		use(wMain)
		bp := ends[0]
		same := true
		for k := 1; k < len(opts); k++ {
			e := ends[k]
			if e.A != bp.A || e.NVis != bp.NVis {
				same = false
			}
			if (e.A < bp.A && e.NVis >= bp.NVis) || (e.NVis > bp.NVis && e.A <= bp.A) {
				pick, bp = k, e
			}
		}
		if same {
			nSame++
		}
		o := opts[pick]
		switch o.kind {
		case 0:
			nPickG++
		case 1:
			nPickP++
		case 2:
			nPickAlt++
			copy(seq[i:], o.alt)
			for k := i; k < i+len(o.alt); k++ {
				groups[k] = nil // alternative legs have no planned connector: run them greedily
			}
			lockUntil = i + len(o.alt) - 1
		}
		// execute on the real day: the chosen action for leg i only (an alt block: its first leg)
		use(wMain)
		if o.kind == 2 {
			st = c.swApply(st, seq, groups, i, i+1, swOpt{kind: 0}, nil)
		} else {
			st = c.swApply(st, seq, groups, i, i+1, o, nil)
		}
		i++
		if st.A > t0+40*3600 {
			break
		}
	}
	liveW = nil
	use(wMain)
	tm, _, fs := c.complete(st, t0, 600, nil, nil)
	return tm, fs
}

// like resolveDirs but keeps every position (a leg missing in this world stays as it is and simply fails)
func resolveDirsKeep(seq []Leg) []Leg {
	out := make([]Leg, len(seq))
	for i, L := range seq {
		out[i] = L
		if L0 := (Leg{L.Route, 0, L.From, L.To}); canon(L0).OK {
			out[i] = L0
		} else if L1 := (Leg{L.Route, 1, L.From, L.To}); canon(L1).OK {
			out[i] = L1
		}
	}
	return out
}

// ---------- PART B: precompute alternative blocks at risky legs (offline, on the fit-day pool only) ----------
var swAlts map[int][][]Leg

func (c *CSA) replayOld(w *World, seq []Leg, t0 int32, times *[]int32) int32 {
	oldX := xExec
	xExec = false
	use(w)
	st := startState(w, seq, t0)
	tm, _, fs := c.evalFrom(st, seq, t0, 600, nil, times)
	xExec = oldX
	use(wMain)
	if tm >= INF || fs.NVis < N {
		return 40 * 3600
	}
	return tm
}

func swPrep(seq []Leg, t0 int32) map[int][][]Leg {
	c := newCSA()
	pool := wFore[1 : 1+livePoolN]
	if len(pool) == 0 {
		panic("switch needs LIVE_POOL fit days")
	}
	B := envInt("SW_B", 4)
	K := envInt("SW_K", 8)
	tol := int32(envInt("SW_TOL", 900))
	use(wStatic)
	base := resolveDirsKeep(seq)
	var tt []int32
	c.replayOld(wStatic, base, t0, &tt)
	// per-leg lag weight: how much further behind the timetable the fit days fall on each leg
	wt := make([]float64, len(base))
	baseT := make([]int32, len(pool))
	for d, w := range pool {
		var tm []int32
		use(w)
		bs := resolveDirsKeep(seq)
		baseT[d] = c.replayOld(w, bs, t0, &tm)
		prev := int32(0)
		for i := 0; i < len(tm) && i < len(tt); i++ {
			lag := tm[i] - tt[i]
			if dl := lag - prev; dl > 0 {
				wt[i] += float64(dl) / 60
			}
			prev = lag
		}
	}
	idx := make([]int, len(wt))
	for i := range idx {
		idx[i] = i
	}
	sort.Slice(idx, func(a, b int) bool { return wt[idx[a]] > wt[idx[b]] })
	alts := map[int][][]Leg{}
	used := map[int]bool{}
	for _, i := range idx {
		if len(alts) >= K {
			break
		}
		p := i - 1 // the loss shows up at leg i but is often caused by the leg before
		if p < 0 {
			p = 0
		}
		if p+B > len(base) || used[p] {
			continue
		}
		used[p] = true
		blk := base[p : p+B]
		// candidate blocks (same length): adjacent swaps, single flips, reversed block, alternate lines
		var cands [][]Leg
		mk := func(f func(b []Leg)) {
			b := append([]Leg(nil), blk...)
			f(b)
			cands = append(cands, b)
		}
		for k := 0; k+1 < B; k++ {
			k := k
			mk(func(b []Leg) { b[k], b[k+1] = b[k+1], b[k] })
		}
		for k := 0; k < B; k++ {
			k := k
			mk(func(b []Leg) { b[k] = flip(b[k]) })
		}
		mk(func(b []Leg) {
			for x, y := 0, B-1; x < y; x, y = x+1, y-1 {
				b[x], b[y] = b[y], b[x]
			}
			for x := range b {
				b[x] = flip(b[x])
			}
		})
		use(wStatic)
		for k := 0; k < B; k++ {
			L := blk[k]
			for r := range routes {
				if int16(r) == L.Route {
					continue
				}
				for _, d := range []int8{0, 1} {
					if nl := (Leg{int16(r), d, L.From, L.To}); canon(nl).OK {
						k := k
						mk(func(b []Leg) { b[k] = nl })
						break
					}
				}
			}
		}
		type sc struct {
			b    []Leg
			mean float64
		}
		var keep []sc
		for _, cb := range cands {
			full := append(append(append([]Leg(nil), base[:p]...), cb...), base[p+B:]...)
			worst, best := int32(-1<<30), int32(1<<30)
			var sum int64
			for d, w := range pool {
				x := c.replayOld(w, full, t0, nil) - baseT[d]
				sum += int64(x)
				worst = max(worst, x)
				best = min(best, x)
				if worst > tol {
					break
				}
			}
			if worst <= tol && best < -60 {
				keep = append(keep, sc{cb, float64(sum) / float64(len(pool))})
			}
		}
		sort.Slice(keep, func(a, b int) bool { return keep[a].mean < keep[b].mean })
		for k := 0; k < len(keep) && k < 3; k++ {
			alts[p] = append(alts[p], keep[k].b)
		}
		fmt.Printf("switch point leg %d (lag weight %.0f min): %d candidates, %d kept", p, wt[i], len(cands), len(alts[p]))
		for k := 0; k < len(keep) && k < 3; k++ {
			fmt.Printf(" [mean %+.0fs]", keep[k].mean)
		}
		fmt.Println()
	}
	// static polish: apply alternates jointly, one at a time, kept only if the fit-day mean improves by > 60 s
	// and no fit day ends up more than SW_TOL s worse than the original route
	type pa struct {
		p int
		b []Leg
	}
	var all []pa
	var ps []int
	for p := range alts {
		ps = append(ps, p)
	}
	sort.Ints(ps)
	for _, p := range ps {
		for _, b := range alts[p] {
			all = append(all, pa{p, b})
		}
	}
	cur := append([]Leg(nil), base...)
	curT := append([]int32(nil), baseT...)
	mean := func(v []int32) float64 {
		var s int64
		for _, x := range v {
			s += int64(x)
		}
		return float64(s) / float64(len(v))
	}
	changed := map[int]bool{}
	for _, a := range all {
		clash := false
		for k := a.p; k < a.p+len(a.b); k++ {
			if changed[k] {
				clash = true
			}
		}
		if clash {
			continue
		}
		full := append(append(append([]Leg(nil), cur[:a.p]...), a.b...), cur[a.p+len(a.b):]...)
		var tt []int32
		ok := true
		for d, w := range pool {
			x := c.replayOld(w, full, t0, nil)
			if x-baseT[d] > tol {
				ok = false
				break
			}
			tt = append(tt, x)
		}
		if ok && mean(tt) < mean(curT)-60 {
			cur, curT = full, tt
			for k := a.p; k < a.p+len(a.b); k++ {
				changed[k] = true
			}
			fmt.Printf("polish: block at leg %d adopted, fit-day mean %s\n", a.p, dur(int32(mean(curT))))
		}
	}
	fmt.Printf("polish: fit-day mean %s -> %s\n", dur(int32(mean(baseT))), dur(int32(mean(curT))))
	swPolished = cur
	if f := os.Getenv("POLISH_OUT"); f != "" {
		writeLegs(f, cur, t0)
	}
	use(wMain)
	return alts
}

var swPolished []Leg
