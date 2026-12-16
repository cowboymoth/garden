//go:build ignore

// livepreds.go - drop-in loader for the replanner (swarm/rp2). Copy this file into swarm/rp2/ and delete the
// "go:build ignore" line; it uses rp2's own Pred/PredStop types, so it adds no new types.
//
//   preds, now, err := latestPreds()        // newest recorded snapshot set (shadow run)
//   preds, now, err := predsAt(now)         // snapshot set at/just before clock `now` of service day LIVE_DAY (replay)
//
// Both shell out to live/snap.py (about 0.1 s, single process) and parse its JSON:
//   {"now": int, "day": "YYYY-MM-DD", "snap": {feed: "YYYYMMDD-HHMMSS"}, "warnings": [str],
//    "preds": [{"Trip": str, "Route": str, "Dir": 0|1, "Stops": [{"Stop": str, "Arr": int, "Dep": int}]}]}
// Times = seconds after LOCAL midnight of the service day, continuing past 86400 after midnight. Dir 0 = N, 1 = S.
// Stops already passed (time < now-60) are left out. Trip = "<start_date>/<trip_id>" (unique across days).
//
// Env: LIVE_DAY=YYYY-MM-DD fixes the service day (REQUIRED for a run that crosses midnight, otherwise snap.py
// uses the snapshot's own date and the clock would restart at 0). Shadow run hookup, as solver.go suggests:
//   liveBuilder = func(now int32, f *World) *World { p, _, _ := latestPreds(); return buildPredWorld(now, p, f, 0) }

package main

import (
	"encoding/json"
	"fmt"
	"os"
	"os/exec"
	"time"
)

const snapPy = "/Users/arakelian/Desktop/garden/subway/live/snap.py"

type snapJSON struct {
	Now      int32    `json:"now"`
	Day      string   `json:"day"`
	Warnings []string `json:"warnings"`
	Preds    []Pred   `json:"preds"` // field names match Pred/PredStop exactly, so no tags are needed there
}

func runSnap(when string) ([]Pred, int32, error) {
	args := []string{snapPy, when}
	if d := os.Getenv("LIVE_DAY"); d != "" {
		args = append(args, "--day", d)
	}
	out, err := exec.Command("python3", args...).Output()
	if err != nil {
		return nil, 0, fmt.Errorf("snap.py %s: %v", when, err)
	}
	var j snapJSON
	if err := json.Unmarshal(out, &j); err != nil {
		return nil, 0, err
	}
	for _, w := range j.Warnings {
		fmt.Fprintln(os.Stderr, "livepreds:", w)
	}
	return j.Preds, j.Now, nil
}

// latestPreds: the newest recorded snapshot set and its clock.
func latestPreds() ([]Pred, int32, error) { return runSnap("latest") }

// predsAt: the snapshot set the runner's app would have shown at clock `now` of service day LIVE_DAY.
func predsAt(now int32) ([]Pred, int32, error) {
	d := os.Getenv("LIVE_DAY")
	day, err := time.ParseInLocation("2006-01-02", d, time.Local)
	if err != nil {
		return nil, 0, fmt.Errorf("predsAt needs LIVE_DAY=YYYY-MM-DD: %v", err)
	}
	t := day.Add(time.Duration(now) * time.Second) // absolute seconds after local midnight, as snap.py counts
	return runSnap(t.Format("2006-01-02 15:04:05"))
}
