package validator

import (
	"context"
	"fmt"
	"testing"

	"ordercheck/internal/money"
	"ordercheck/internal/order"
	"ordercheck/internal/rules"
)

func usOrder(items ...order.LineItem) *order.Order {
	return &order.Order{
		ID:       "T-1",
		Currency: money.USD,
		ShipTo:   order.Address{Line1: "1 Main St", City: "Austin", PostalCode: "73301", Country: "US"},
		Items:    items,
	}
}

func item(sku, cat string, cents int64) order.LineItem {
	return order.LineItem{SKU: sku, Title: sku, Category: cat, Quantity: 1, UnitPrice: money.Money(cents)}
}

func standard(t *testing.T) *Validator {
	t.Helper()
	v := New()
	must(t, v.Register(&rules.QuantityRule{Base: rules.Base{RuleID: "quantity"}, MaxLines: 10, MaxPerSKU: 5}))
	must(t, v.Register(&rules.AddressRule{Base: rules.Base{RuleID: "address", DependsOn: []string{"quantity"}}, ShipsTo: map[string]bool{"US": true}}))
	must(t, v.Register(rules.NewProhibitedItemsRule("prohibited", []string{"quantity"}, []string{"fireworks"}, nil, nil, nil)))
	must(t, v.Register(&rules.PriceRangeRule{Base: rules.Base{RuleID: "price", DependsOn: []string{"prohibited"}}, MinItemUSD: 100, MaxItemUSD: 100000}))
	return v
}

func must(t *testing.T, err error) {
	t.Helper()
	if err != nil {
		t.Fatal(err)
	}
}

func status(t *testing.T, rep *Report, id string) rules.Status {
	t.Helper()
	res, ok := rep.Result(id)
	if !ok {
		t.Fatalf("no result for %s", id)
	}
	return res.Status
}

func TestValidOrderPasses(t *testing.T) {
	rep, err := standard(t).Validate(context.Background(), usOrder(item("A", "toys", 1500)))
	must(t, err)
	if !rep.Valid {
		t.Fatalf("expected valid, got\n%s", rep)
	}
}

func TestProhibitedFailsAndPriceIsSkipped(t *testing.T) {
	rep, err := standard(t).Validate(context.Background(), usOrder(item("B", "fireworks", 1500)))
	must(t, err)
	if rep.Valid {
		t.Fatal("expected invalid")
	}
	if got := status(t, rep, "prohibited"); got != rules.Fail {
		t.Errorf("prohibited = %s", got)
	}
	if got := status(t, rep, "price"); got != rules.Skipped {
		t.Errorf("price = %s, want SKIPPED", got)
	}
}

func TestPriceOutOfRange(t *testing.T) {
	rep, err := standard(t).Validate(context.Background(), usOrder(item("C", "toys", 50)))
	must(t, err)
	if got := status(t, rep, "price"); got != rules.Fail {
		t.Errorf("price = %s, want FAIL", got)
	}
}

func TestDuplicateRegisterRejected(t *testing.T) {
	v := standard(t)
	if err := v.Register(&rules.QuantityRule{Base: rules.Base{RuleID: "quantity"}}); err == nil {
		t.Fatal("expected error for duplicate id")
	}
}

func TestUnregisterRemovesRule(t *testing.T) {
	v := standard(t)
	must(t, v.Unregister("prohibited"))
	rep, err := v.Validate(context.Background(), usOrder(item("B", "fireworks", 1500)))
	must(t, err)
	if _, ok := rep.Result("prohibited"); ok {
		t.Fatal("prohibited still ran after Unregister")
	}
}

func TestUnregisterReconnects(t *testing.T) {
	v := standard(t)
	must(t, v.Unregister("prohibited"))
	if ids, got := fmt.Sprint(v.RuleIDs()), fmt.Sprint(v.Prereqs("price")); ids != "[address price quantity]" || got != "[quantity]" {
		t.Fatalf("rules = %s, price prereqs = %s; want [address price quantity], [quantity]", ids, got)
	}
	rep, err := v.Validate(context.Background(), usOrder()) // no items: quantity fails
	must(t, err)
	for id, want := range map[string]rules.Status{"quantity": rules.Fail, "address": rules.Skipped, "price": rules.Skipped} {
		if got := status(t, rep, id); got != want {
			t.Errorf("%s = %s, want %s", id, got, want)
		}
	}
}

func TestRegisterRejectsUnregisteredPrereq(t *testing.T) {
	cases := []struct {
		id, want string
		prereqs  []string
	}{
		{"fraud", `rule fraud: prerequisite "ledger" is not registered`, []string{"ledger"}},
		{"loop", `rule loop: prerequisite "loop" is not registered`, []string{"loop"}},
		{"late", `rule late: prerequisite "ghost" is not registered`, []string{"quantity", "ghost"}},
		{"quantity", "rule quantity already registered", []string{"ghost"}},
	}
	for _, c := range cases {
		v := standard(t)
		err := v.Register(&rules.QuantityRule{Base: rules.Base{RuleID: c.id, DependsOn: c.prereqs}})
		if err == nil || err.Error() != c.want {
			t.Errorf("%s: err = %v, want %q", c.id, err, c.want)
		}
		if ids := fmt.Sprint(v.RuleIDs()); ids != "[address price prohibited quantity]" || v.dag.Len() != 4 {
			t.Errorf("%s: rules = %s, %d graph nodes; want the 4 standard rules unchanged", c.id, ids, v.dag.Len())
		}
		if rep, err := v.Validate(context.Background(), usOrder(item("A", "toys", 1500))); err != nil || !rep.Valid {
			t.Errorf("%s: a valid order after the rejected rule: %v\n%s", c.id, err, rep)
		}
	}
}
