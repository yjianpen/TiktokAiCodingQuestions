package validator

import (
	"fmt"
	"sort"
	"strings"
	"sync"
	"time"

	"ordercheck/internal/rules"
)

// Report is the outcome of validating one order.
type Report struct {
	OrderID string         `json:"order_id"`
	Valid   bool           `json:"valid"`
	Results []rules.Result `json:"results"`
}

func newReport(orderID string, results map[string]rules.Result) *Report {
	r := &Report{OrderID: orderID, Valid: true}
	for _, res := range results {
		r.Results = append(r.Results, res)
		if res.Status != rules.Pass {
			r.Valid = false
		}
	}
	sort.Slice(r.Results, func(i, j int) bool { return r.Results[i].RuleID < r.Results[j].RuleID })
	return r
}

// Result returns the result for one rule, if it ran or was skipped.
func (r *Report) Result(ruleID string) (rules.Result, bool) {
	for _, res := range r.Results {
		if res.RuleID == ruleID {
			return res, true
		}
	}
	return rules.Result{}, false
}

func (r *Report) String() string {
	var b strings.Builder
	verdict := "VALID"
	if !r.Valid {
		verdict = "INVALID"
	}
	fmt.Fprintf(&b, "order %s: %s\n", r.OrderID, verdict)
	for _, res := range r.Results {
		fmt.Fprintf(&b, "  %-12s %-7s %s\n", res.RuleID, res.Status, strings.Join(res.Messages, "; "))
	}
	return b.String()
}

// Stats are process-wide counters exported to the metrics endpoint.
type Stats struct {
	mu        sync.Mutex
	Validated int
	Invalid   int
	Errors    int
	TotalTime time.Duration
}

func (s *Stats) record(r *Report, d time.Duration) {
	s.mu.Lock()
	defer s.mu.Unlock()
	s.Validated++
	if !r.Valid {
		s.Invalid++
	}
	s.TotalTime += d
}

func (s *Stats) recordError() {
	s.mu.Lock()
	defer s.mu.Unlock()
	s.Errors++
}
