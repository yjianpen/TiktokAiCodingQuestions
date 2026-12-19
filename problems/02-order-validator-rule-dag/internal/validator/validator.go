// Package validator runs registered rules against an order in dependency order.
package validator

import (
	"context"
	"fmt"
	"sort"
	"strings"
	"sync"
	"time"

	"ordercheck/internal/graph"
	"ordercheck/internal/order"
	"ordercheck/internal/rules"
)

// DefaultRuleTimeout bounds how long a single rule may run.
const DefaultRuleTimeout = 200 * time.Millisecond

// Validator is safe for concurrent use: checkout calls Validate from many
// goroutines while the rules admin endpoint calls Register/Unregister.
type Validator struct {
	mu          sync.RWMutex
	dag         *graph.DAG
	rules       map[string]rules.Rule
	RuleTimeout time.Duration
	Stats       *Stats
}

// New returns an empty validator.
func New() *Validator {
	return &Validator{
		dag:         graph.New(),
		rules:       map[string]rules.Rule{},
		RuleTimeout: DefaultRuleTimeout,
		Stats:       &Stats{},
	}
}

// Register adds a rule and its dependency edges. Every prerequisite must already be
// registered, so a rule can never run as if a missing prerequisite had passed, and no
// cycle can form. On an error the validator is unchanged.
func (v *Validator) Register(r rules.Rule) error {
	v.mu.Lock()
	defer v.mu.Unlock()
	id := r.ID()
	if _, exists := v.rules[id]; exists {
		return fmt.Errorf("rule %s already registered", id)
	}
	for _, p := range r.Prereqs() {
		if _, ok := v.rules[p]; !ok {
			return fmt.Errorf("rule %s: prerequisite %q is not registered", id, p)
		}
	}
	v.rules[id] = r
	v.dag.AddNode(id)
	for _, p := range r.Prereqs() {
		v.dag.AddEdge(p, id)
	}
	return nil
}

// RegisterAll adds several rules at once, in any order: each prerequisite must be
// registered already or be in the batch. It adds all of them or, on an error, none; errors
// name the rules involved, and a cycle is shown as a path such as "a -> b -> a".
func (v *Validator) RegisterAll(rs ...rules.Rule) error {
	v.mu.Lock()
	defer v.mu.Unlock()
	batch := make(map[string]rules.Rule, len(rs))
	for _, r := range rs {
		if _, exists := v.rules[r.ID()]; exists {
			return fmt.Errorf("rule %s already registered", r.ID())
		}
		if _, twice := batch[r.ID()]; twice {
			return fmt.Errorf("rule %s appears twice in the batch", r.ID())
		}
		batch[r.ID()] = r
	}
	for _, r := range rs {
		for _, p := range r.Prereqs() {
			_, registered := v.rules[p]
			if _, inBatch := batch[p]; !registered && !inBatch {
				return fmt.Errorf("rule %s: prerequisite %q is not registered", r.ID(), p)
			}
		}
	}
	for _, r := range rs { // every new edge ends at a new rule, so removing those undoes it
		v.dag.AddNode(r.ID())
		for _, p := range r.Prereqs() {
			v.dag.AddEdge(p, r.ID())
		}
	}
	if cycle := v.dag.FindCycle(); cycle != nil {
		for id := range batch {
			v.dag.RemoveNode(id)
		}
		return fmt.Errorf("rules form a cycle: %s", strings.Join(cycle, " -> "))
	}
	for id, r := range batch {
		v.rules[id] = r
	}
	return nil
}

// Unregister removes a rule. Its prerequisites become prerequisites of the rules that
// depended on it, so they still run only after those prerequisites pass.
func (v *Validator) Unregister(id string) error {
	v.mu.Lock()
	defer v.mu.Unlock()
	if _, ok := v.rules[id]; !ok {
		return fmt.Errorf("rule %s is not registered", id)
	}
	delete(v.rules, id)
	v.dag.RemoveNodeReconnect(id)
	return nil
}

// RuleIDs lists registered rules, sorted.
func (v *Validator) RuleIDs() []string {
	v.mu.RLock()
	defer v.mu.RUnlock()
	ids := make([]string, 0, len(v.rules))
	for id := range v.rules {
		ids = append(ids, id)
	}
	sort.Strings(ids)
	return ids
}

// Prereqs returns the current prerequisites of a rule as the graph sees them.
func (v *Validator) Prereqs(id string) []string {
	v.mu.RLock()
	defer v.mu.RUnlock()
	return v.dag.Prereqs(id)
}

// Validate checks one order. Rules in the same dependency level run in parallel.
func (v *Validator) Validate(ctx context.Context, o *order.Order) (*Report, error) {
	v.mu.RLock()
	defer v.mu.RUnlock()
	start := time.Now()

	levels, err := v.dag.TopoLevels()
	if err != nil {
		v.Stats.recordError()
		return nil, fmt.Errorf("validator misconfigured: %w", err)
	}

	results := make(map[string]rules.Result, len(v.rules))
	// Only this goroutine reads or writes results. Each rule's goroutine writes its own slot
	// of out, and the slots are copied into results once the whole level has finished.
	for _, level := range levels {
		var wg sync.WaitGroup
		out := make([]rules.Result, len(level))
		var launched []int
		for i, id := range level {
			rule, ok := v.rules[id]
			if !ok {
				// Node exists only because another rule named it as a prerequisite.
				continue
			}
			if pre := blockingPrereq(v.dag.Prereqs(id), results); pre != "" {
				results[id] = rules.Result{RuleID: id, Status: rules.Skipped, Messages: []string{"prerequisite " + pre + " did not pass"}}
				continue
			}
			wg.Add(1)
			launched = append(launched, i)
			go func(slot *rules.Result, r rules.Rule) {
				defer wg.Done()
				*slot = v.run(ctx, r, o)
			}(&out[i], rule)
		}
		wg.Wait()
		for _, i := range launched {
			results[level[i]] = out[i]
		}
	}

	rep := newReport(o.ID, results)
	v.Stats.record(rep, time.Since(start))
	return rep, nil
}

// blockingPrereq returns the first prerequisite whose result is not a pass.
func blockingPrereq(prereqs []string, results map[string]rules.Result) string {
	for _, p := range prereqs {
		if res, ok := results[p]; ok && res.Status != rules.Pass {
			return p
		}
	}
	return ""
}

// run executes one rule with a timeout and turns panics into ERROR results.
// The recover sits in the goroutine that calls Check: recover only stops a panic in its own goroutine.
func (v *Validator) run(ctx context.Context, r rules.Rule, o *order.Order) rules.Result {
	ctx, cancel := context.WithTimeout(ctx, v.RuleTimeout)
	defer cancel()
	done := make(chan rules.Result, 1) // one send: Check's result or the panic's ERROR
	go func() {
		defer func() {
			if p := recover(); p != nil {
				done <- rules.Result{RuleID: r.ID(), Status: rules.Error, Messages: []string{fmt.Sprint("panic: ", p)}}
			}
		}()
		done <- r.Check(ctx, o)
	}()
	select {
	case res := <-done:
		return res
	case <-ctx.Done():
		return rules.Result{RuleID: r.ID(), Status: rules.Error, Messages: []string{"timed out"}}
	}
}
