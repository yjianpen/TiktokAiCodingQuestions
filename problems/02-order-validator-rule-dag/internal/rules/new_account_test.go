package rules

import (
	"context"
	"testing"

	"ordercheck/internal/money"
	"ordercheck/internal/order"
)

func TestNewAccountLimit(t *testing.T) {
	rule := &NewAccountLimitRule{Base: Base{RuleID: "new_account_limit"}, MinAccountAgeDays: 30, MaxOrderUSD: 50000}
	cases := []struct {
		name  string
		age   int
		c     money.Currency
		price money.Money // one line, quantity 2, so the subtotal is twice this
		want  Status
	}{
		{"29 days, $500.02: over the limit", 29, money.USD, 25001, Fail},
		{"29 days, exactly $500.00: allowed", 29, money.USD, 25000, Pass},
		{"exactly 30 days, $500.02: no longer new", 30, money.USD, 25001, Pass},
		{"0 days, $500.00: allowed", 0, money.USD, 25000, Pass},
		{"29 days, ¥74,628 is $500.01 after conversion", 29, money.JPY, 37314, Fail},
		{"29 days, ¥74,626 is $499.99 after conversion", 29, money.JPY, 37313, Pass},
		{"29 days, unknown currency: ERROR, not a pass", 29, money.Currency("CHF"), 100, Error},
		{"400 days, unknown currency: not new, so no conversion", 400, money.Currency("CHF"), 100, Pass},
	}
	for _, tc := range cases {
		o := &order.Order{AccountAgeDays: tc.age, Currency: tc.c, Items: []order.LineItem{{SKU: "S", Quantity: 2, UnitPrice: tc.price}}}
		got := rule.Check(context.Background(), o)
		if got.Status != tc.want || got.RuleID != "new_account_limit" || (tc.want == Pass) != (len(got.Messages) == 0) {
			t.Errorf("%s: Check() = %+v, want %s", tc.name, got, tc.want)
		}
	}
}
