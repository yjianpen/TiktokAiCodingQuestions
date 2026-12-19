package rules

import (
	"context"
	"fmt"

	"ordercheck/internal/order"
)

// QuantityRule limits line count and per-SKU quantity (anti-reseller).
type QuantityRule struct {
	Base
	MaxLines  int
	MaxPerSKU int
}

func (r *QuantityRule) Check(_ context.Context, o *order.Order) Result {
	if len(o.Items) == 0 {
		return r.fail("order has no items")
	}
	if r.MaxLines > 0 && len(o.Items) > r.MaxLines {
		return r.fail("order has %d lines, max %d", len(o.Items), r.MaxLines)
	}
	perSKU := map[string]int{}
	var msgs []string
	for _, it := range o.Items {
		if it.Quantity <= 0 {
			msgs = append(msgs, fmt.Sprintf("%s: quantity must be positive", it.SKU))
			continue
		}
		perSKU[it.SKU] += it.Quantity
	}
	for sku, n := range perSKU {
		if r.MaxPerSKU > 0 && n > r.MaxPerSKU {
			msgs = append(msgs, fmt.Sprintf("%s: quantity %d exceeds %d", sku, n, r.MaxPerSKU))
		}
	}
	if len(msgs) > 0 {
		return r.failAll(msgs)
	}
	return r.pass()
}
