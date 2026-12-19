package rules

import (
	"context"

	"ordercheck/internal/money"
	"ordercheck/internal/order"
)

// PriceRangeRule bounds each unit price and the order subtotal, in USD.
type PriceRangeRule struct {
	Base
	MinItemUSD  money.Money // cents
	MaxItemUSD  money.Money // cents
	MaxOrderUSD money.Money // cents; 0 means no limit
}

func (r *PriceRangeRule) Check(_ context.Context, o *order.Order) Result {
	var msgs []string
	for _, it := range o.Items {
		usd, err := money.ToUSDCents(it.UnitPrice, o.Currency)
		if err != nil {
			return Result{RuleID: r.RuleID, Status: Error, Messages: []string{err.Error()}}
		}
		if usd < r.MinItemUSD {
			msgs = append(msgs, it.SKU+": price "+money.FormatUSD(usd)+" below minimum "+money.FormatUSD(r.MinItemUSD))
		}
		if r.MaxItemUSD > 0 && usd > r.MaxItemUSD {
			msgs = append(msgs, it.SKU+": price "+money.FormatUSD(usd)+" above maximum "+money.FormatUSD(r.MaxItemUSD))
		}
	}
	if r.MaxOrderUSD > 0 {
		total, err := money.ToUSDCents(o.Subtotal(), o.Currency)
		if err != nil {
			return Result{RuleID: r.RuleID, Status: Error, Messages: []string{err.Error()}}
		}
		if total > r.MaxOrderUSD {
			msgs = append(msgs, "order subtotal "+money.FormatUSD(total)+" above maximum "+money.FormatUSD(r.MaxOrderUSD))
		}
	}
	if len(msgs) > 0 {
		return r.failAll(msgs)
	}
	return r.pass()
}
