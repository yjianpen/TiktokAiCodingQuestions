// Package rules contains the validation rules an order must pass.
package rules

import (
	"context"
	"fmt"

	"ordercheck/internal/order"
)

// Status is the outcome of one rule.
type Status string

const (
	Pass    Status = "PASS"
	Fail    Status = "FAIL"
	Skipped Status = "SKIPPED" // not run because a prerequisite did not pass
	Error   Status = "ERROR"   // the rule itself could not run
)

// Result is what a rule reports.
type Result struct {
	RuleID   string   `json:"rule_id"`
	Status   Status   `json:"status"`
	Messages []string `json:"messages,omitempty"`
}

// Rule checks one aspect of an order.
type Rule interface {
	ID() string
	// Prereqs lists rule IDs that must pass before this rule runs.
	Prereqs() []string
	Check(ctx context.Context, o *order.Order) Result
}

// Base implements ID and Prereqs; embed it in concrete rules.
type Base struct {
	RuleID    string
	DependsOn []string
}

func (b Base) ID() string        { return b.RuleID }
func (b Base) Prereqs() []string { return b.DependsOn }

func (b Base) pass() Result { return Result{RuleID: b.RuleID, Status: Pass} }

func (b Base) fail(format string, args ...any) Result {
	return Result{RuleID: b.RuleID, Status: Fail, Messages: []string{fmt.Sprintf(format, args...)}}
}

func (b Base) failAll(msgs []string) Result {
	return Result{RuleID: b.RuleID, Status: Fail, Messages: msgs}
}
