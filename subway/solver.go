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
	replan := os.Getenv("REPLAN") != ""
	tinfoM, tstM := readTrips(GTFS)
	type rawSet struct {
		tinfo map[string]rawTrip
		tst   map[string][]st
		offs  []int32
	}
	var fore []rawSet
	rsaDays := os.Getenv("RSA_DAYS")
	if replan || rsaDays != "" {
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
					w.foot[a] = append(w.foot[a], Foot{int32(b), v + runTax})
					w.footM[a] = append(w.footM[a], d)
				} else if d <= MAX_WALKM {
					// RUN_TAX: extra seconds on every street run (deep stations, traffic lights, crowds); RUN_SLOW: % slower
					w.foot[a] = append(w.foot[a], Foot{int32(b), WALK_OH + runTax + int32(d*DETOUR/RUN_MPS*(1+float64(runSlow)/100))})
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
	// HOP chaining: if the next planned leg starts where this one ends, compare (a) the train chosen above, then the
	// first train of the next leg, against (b) a train of the NEXT leg's line that also serves this stretch, so the
	// runner stays on board. Take whichever reaches the end of the next leg first. HOP=1 turns it on.
	if hopChain && hopHint != nil && hopHint.From == L.To && hopHint.Route != trips[ti].Route {
		H := *hopHint
		arrA := INF
		{
			t := &trips[ti]
			for qq := q + 1; int(qq) < len(t.Stops); qq++ { // chosen train happens to continue to H.To
				if t.Stops[qq] == H.To && t.Route == H.Route && t.Dir == H.Dir {
					arrA = t.Arr[qq]
					break
				}
			}
			if arrA >= INF {
				if t2, _, q2 := findTrip(H, bestArr+CHG, 60); t2 >= 0 {
					arrA = trips[t2].Arr[q2]
				}
			}
		}
		k := (int(H.Route)*2+int(H.Dir))*N + int(L.From)
		d := depsByK[k]
		i := sort.Search(len(d), func(i int) bool { return d[i].Dep >= b })
		for n := 0; i < len(d) && n < 12 && d[i].Dep < arrA; i, n = i+1, n+1 {
			t := &trips[d[i].Trip]
			var got Bits
			qL := int16(-1)
			for qq := d[i].Pos; int(qq) < len(t.Stops); qq++ {
				got.Set(t.Stops[qq])
				if qL < 0 && t.Stops[qq] == L.To {
					if !need.SubsetOf(&got) {
						break
					}
					qL = qq
				}
				if qL >= 0 && t.Stops[qq] == H.To {
					if t.Arr[qq] < arrA {
						arrA = t.Arr[qq]
						ti, p, q, bestArr = d[i].Trip, d[i].Pos, qL, t.Arr[qL]
						nHopChain++
					}
					break
				}
			}
		}
	}
	// BLEND: improvise as usual, but if this planned step's next train is more than BLEND_WAIT seconds away, treat the
	// line as broken today and skip the step; its stations are picked up later (greedy completion at the end).
	if blendWait > 0 && st.FirstDep != 0 && !force && trips[ti].Dep[p]-b > blendWait {
		nBlendSkips++
		return true
	}
	st.ride(ti, p, q, log)
	return true
}

var blendWait = int32(envInt("BLEND_WAIT", 0))
var nBlendSkips int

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
	if wStatic != nil && log != nil && lookK <= 1 {
		return c.evalReplan(st, seq, t0, lambda, log)
	}
	return c.evalFrom(st, seq, t0, lambda, log, nil)
}

// evalFrom runs legs in order from a given state, then greedy completion.
// times (optional) receives the clock after each leg (same length as seq).
func (c *CSA) evalFrom(st State, seq []Leg, t0 int32, lambda float64, log *[]Action, times *[]int32) (int32, []Leg, State) {
	var done []Leg
	if lookK > 1 {
		// LOOKK policy (delay catcher, perfect-foresight ceiling): before every step, try every order of the
		// next lookK planned legs (plus the leg after them as an anchor) on the trains that actually ran,
		// and do the first leg of whichever order finishes that block soonest (ties -> plan order).
		// Receding horizon: re-decide after every leg. LOOK_MARGIN = seconds a reorder must save.
		pending := append([]Leg(nil), seq...)
		for len(pending) > 0 && st.NVis < N {
			K := lookK
			if K > len(pending) {
				K = len(pending)
			}
			win := pending[:K]
			score := func(order []int) (int32, int) {
				s2 := st
				inStatic := false
				toStatic := func() {
					if inStatic || wStatic == nil {
						return
					}
					inStatic = true
					use(wStatic)
					CHG += int32(lookPad)
					s2.LT = -1 // the timetable world numbers trips differently: treat the runner as on foot
					if s2.B < s2.A {
						s2.B = s2.A
					}
				}
				defer func() {
					if inStatic {
						CHG -= int32(lookPad)
						use(wMain)
					}
				}()
				// knowledge model: LOOK_STATIC alone = timetable only; with LOOK_LIVE the first LOOK_LIVE_LEGS legs of
				// each candidate use the trains that really ran (what the live feed shows), the rest the timetable.
				if lookStatic && !lookLiveWin {
					toStatic()
				}
				if lookPool && len(wFore) > 0 {
					// first leg on the trains that really run (live feed), then the rest of the window + plan judged
					// as the AVERAGE finish over several other recorded days (steadier than one timetable rollout)
					c.execLeg(&s2, win[order[0]], nil, false)
					if s2.NVis == N {
						return s2.Finish, N
					}
					rest := make([]Leg, 0, len(pending))
					for _, j := range order[1:] {
						rest = append(rest, win[j])
					}
					rest = append(rest, pending[K:]...)
					saved := lookK
					lookK = 0
					CHG += int32(lookPad)
					sum := int64(0)
					for _, w := range wFore {
						use(w)
						s3 := s2
						s3.LT = -1
						if s3.B < s3.A {
							s3.B = s3.A
						}
						tm, _, fs := c.evalFrom(s3, rest, t0, lambda, nil, nil)
						if tm >= INF {
							sum += int64(s2.A) + 40*3600
						} else {
							sum += int64(fs.Finish)
						}
					}
					CHG -= int32(lookPad)
					use(wMain)
					lookK = saved
					return int32(sum / int64(len(wFore))), N
				}
				for idx, j := range order {
					if lookLiveWin && idx == lookLiveLegs {
						toStatic()
					}
					c.execLeg(&s2, win[j], nil, false)
					if s2.NVis == N {
						return s2.Finish, s2.NVis
					}
				}
				if lookFull {
					if lookLiveWin {
						toStatic()
					}
					saved := lookK
					lookK = 0
					tm, _, s3 := c.evalFrom(s2, pending[K:], t0, lambda, nil, nil)
					lookK = saved
					if tm >= INF {
						return INF, s3.NVis
					}
					return s3.Finish, N
				}
				if K < len(pending) {
					c.execLeg(&s2, pending[K], nil, false)
				}
				return s2.A, s2.NVis
			}
			base := make([]int, K)
			for i := range base {
				base[i] = i
			}
			bA, bN := score(base)
			bestFirst, bestSc := 0, int64(bA)
			var bestOrder []int
			permute(K, func(order []int) {
				if bA >= INF {
					return // the plan itself can't be judged from here: never switch on that basis
				}
				if order[0] == 0 {
					return // plan-first orders: only the baseline counts (we execute one leg anyway)
				}
				a, n := score(order)
				if lookStrict && n < bN {
					return // sure-win rule: never trade stations for time
				}
				sc := int64(a) + int64(bN-n)*600 + int64(lookMargin)
				if lookStrict {
					sc = int64(a) + int64(lookMargin) // no credit for grabbing stations early: they'd come later anyway
				}
				if sc < bestSc {
					bestFirst, bestSc = order[0], sc
					bestOrder = append(bestOrder[:0], order...)
				}
			})
			if bestFirst != 0 {
				nLookSwitch++
				if os.Getenv("LOOK_LOG") != "" {
					nm := func(L Leg) string { return routes[L.Route] + " " + stations[L.From].Name + "->" + stations[L.To].Name }
					fmt.Printf("SWITCH at %s (at %s): plan next [%s] -> do [%s] first | block/day end %s -> %s\n", clock(st.A), stations[st.S].Name, nm(win[0]), nm(win[bestFirst]), clock(bA), clock(int32(bestSc-int64(lookMargin))))
				}
			}
			if lookCommit && bestFirst != 0 {
				// commit: run the whole chosen block order, so a postponed leg can't be postponed again and again
				for _, j := range bestOrder {
					before := st.NVis
					if c.execLeg(&st, win[j], log, false) && st.NVis > before {
						done = append(done, win[j])
					}
				}
				pending = pending[K:]
				if st.A > t0+40*3600 {
					return INF, done, st
				}
				continue
			}
			L := pending[bestFirst]
			pending = append(pending[:bestFirst:bestFirst], pending[bestFirst+1:]...)
			before := st.NVis
			if c.execLeg(&st, L, log, false) && st.NVis > before {
				done = append(done, L)
			}
			if st.A > t0+40*3600 {
				return INF, done, st
			}
		}
	} else if flexK > 1 {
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
		for li, L := range seq {
			before := st.NVis
			hopHint = nil
			if li+1 < len(seq) {
				hopHint = &seq[li+1]
			}
			ok := c.execLeg(&st, L, log, false)
			hopHint = nil
			if ok && st.NVis > before {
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

var nKicks, nRaced, nLNS int

// rsaLNS: "ruin and recreate". Remove a block of 3-8 consecutive legs, then re-insert the removed legs one at a
// time (random order) wherever they help most: any position near the hole, either riding direction, or not at all.
// Every option is scored with the real objective, so a whole 1-3 hour stretch can be restructured in one move.
func (c *CSA) rsaLNS(seq []Leg, t0 int32, wt []float64, rng *rand.Rand) ([]Leg, int32) {
	n := len(seq)
	if n < 10 {
		return append([]Leg(nil), seq...), t0
	}
	i := rng.Intn(n)
	if len(wt) == n && rng.Intn(3) > 0 { // usually aim at where time is being lost
		tot := 0.0
		for _, x := range wt {
			tot += x + 2
		}
		u := rng.Float64() * tot
		for j, x := range wt {
			if u -= x + 2; u <= 0 {
				i = clampI(j-rng.Intn(4), 0, n-1)
				break
			}
		}
	}
	k := 3 + rng.Intn(6)
	if i+k > n {
		k = n - i
	}
	removed := append([]Leg(nil), seq[i:i+k]...)
	rng.Shuffle(len(removed), func(a, b int) { removed[a], removed[b] = removed[b], removed[a] })
	cur := append(append([]Leg(nil), seq[:i]...), seq[i+k:]...)
	hi := i // the hole grows as legs go back in
	for _, L := range removed {
		bestE, bestSeq := math.Inf(1), []Leg(nil)
		try := func(s2 []Leg) {
			if e := c.rsaEval(s2, t0, false).energy(); e < bestE {
				bestE, bestSeq = e, s2
			}
		}
		try(append([]Leg(nil), cur...)) // option: leave it out
		for j := clampI(i-3, 0, len(cur)); j <= clampI(hi+3, 0, len(cur)); j++ {
			for _, v := range []Leg{L, flip(L)} {
				if !canon(v).OK {
					continue
				}
				s2 := append(append(append([]Leg(nil), cur[:j]...), v), cur[j:]...)
				try(s2)
			}
		}
		if len(bestSeq) > len(cur) {
			hi++
		}
		cur = bestSeq
	}
	return cur, t0
}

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
		var cand []Leg
		var ct0 int32
		if lns := envInt("RSA_LNS", 0); lns > 0 && rng.Intn(100) < lns {
			cand, ct0 = c.rsaLNS(curSeq, curT0, cur.weight, rng) // big move: rip out a block and rebuild it
			nLNS++
		} else {
			cand, ct0 = rsaMutate(curSeq, curT0, cur.weight, rng)
		}
		n++
		// RACING: try the candidate on a few spread-out days first; if it is clearly worse there, throw it away
		// without running the other days (it would almost never be accepted anyway).
		if k := envInt("RSA_RACE", 6); k > 0 && len(wFit) >= 2*k && len(cur.times) == len(wFit) {
			var d int64
			for j := 0; j < k; j++ {
				i := j * len(wFit) / k
				x := c.runIn(wFit[i], cand, ct0, nil)
				if x >= INF {
					x = 40 * 3600
				}
				d += int64(x - cur.times[i])
			}
			if float64(d)/float64(k) > 3*T+float64(envInt("RSA_RACE_SLACK", 900)) {
				nRaced++
				continue
			}
		}
		r := c.rsaEval(cand, ct0, false)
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
			fmt.Printf("%s lns %d raced-out %d kicks %d tried %d (%.1f/s) accepted %d | current good %s | fit best good %s p25 %s | val best good %s p25 %s\n", time.Now().Format("15:04:05"), nLNS, nRaced, nKicks, n, float64(n)/time.Since(start).Seconds(), acc, f(cur.good), f(best.good), f(best.p25), f(bestVal.good), f(bestVal.p25))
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
		if os.Getenv("REPLAN") != "" {
			lim = 400 * time.Second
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
				if os.Getenv("RSA_DAYS") != "" {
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
		c := newCSA()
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
		}
		// elapsed = first train -> arrival at the last NEW station (the challenge clock; same as
		// verify.py and RSA). Riding on after that does not count. Incomplete runs have no finish,
		// so they still report now - first train.
		if lookK > 1 {
			fmt.Printf("look switches: %d\n", nLookSwitch)
		}
		if hopChain {
			fmt.Printf("hop chains: %d\n", nHopChain)
		}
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


// ---------- LOOKK helpers ----------
var lookK = envInt("LOOKK", 0)
var lookMargin = envInt("LOOK_MARGIN", 60)
var nLookSwitch int
var lookFull = os.Getenv("LOOK_FULL") != ""
var lookStatic = os.Getenv("LOOK_STATIC") != ""
var lookPad = envInt("LOOK_PAD", 60)
var lookLiveWin = os.Getenv("LOOK_LIVE") != ""
var lookPool = os.Getenv("LOOK_POOL") != ""
var lookStrict = os.Getenv("LOOK_STRICT") != ""
var lookCommit = os.Getenv("LOOK_COMMIT") != ""
var lookLiveLegs = envInt("LOOK_LIVE_LEGS", 99)

// permute calls f with every permutation of 0..k-1 (Heap's algorithm; f must not keep the slice).
func permute(k int, f func([]int)) {
	a := make([]int, k)
	for i := range a {
		a[i] = i
	}
	var gen func(n int)
	gen = func(n int) {
		if n == 1 {
			f(a)
			return
		}
		for i := 0; i < n; i++ {
			gen(n - 1)
			if n%2 == 0 {
				a[i], a[n-1] = a[n-1], a[i]
			} else {
				a[0], a[n-1] = a[n-1], a[0]
			}
		}
	}
	gen(k)
}

// ---------- HOP chaining ----------
var hopChain = os.Getenv("HOP") != ""
var hopHint *Leg
var nHopChain int

var runTax = int32(envInt("RUN_TAX", 0))
var runSlow = envInt("RUN_SLOW", 0)
