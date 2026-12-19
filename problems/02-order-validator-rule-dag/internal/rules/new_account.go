package rules

import (
	"context"

	"ordercheck/internal/money"
	"ordercheck/internal/order"
)

// NewAccountLimitRule caps the order subtotal, in USD, for accounts younger than
// MinAccountAgeDays. An account exactly MinAccountAgeDays old is no longer new, and a
// subtotal of exactly MaxOrderUSD is allowed.
type NewAccountLimitRule struct {
	Base
	MinAccountAgeDays int
	MaxOrderUSD       money.Money // cents
}

func (r *NewAccountLimitRule) Check(_ context.Context, o *order.Order) Result {
	if o.AccountAgeDays >= r.MinAccountAgeDays {
		return r.pass()
	}
	total, err := money.ToUSDCents(o.Subtotal(), o.Currency)
	if err != nil {
		return Result{RuleID: r.RuleID, Status: Error, Messages: []string{err.Error()}}
	}
	if total > r.MaxOrderUSD {
		return r.fail("account is %d days old, under %d, and order subtotal %s is above %s",
			o.AccountAgeDays, r.MinAccountAgeDays, money.FormatUSD(total), money.FormatUSD(r.MaxOrderUSD))
	}
	return r.pass()
}
