package validator

import (
	"context"
	"fmt"
	"strings"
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

func TestRegisterAll(t *testing.T) {
	const standardIDs = "[address price prohibited quantity]"
	cases := []struct {
		name    string
		batch   [][]string // each rule: its id, then its prerequisites
		wantErr string     // "<nil>" for success
		wantIDs string
	}{
		{"any order: a prerequisite later in the batch", [][]string{{"limit", "fraud"}, {"fraud", "price"}}, "<nil>",
			"[address fraud limit price prohibited quantity]"},
		{"two rules depend on each other", [][]string{{"b", "a"}, {"a", "b"}}, "rules form a cycle: a -> b -> a", standardIDs},
		{"a cycle hanging off a registered rule", [][]string{{"x", "price", "z"}, {"y", "x"}, {"z", "y"}},
			"rules form a cycle: x -> y -> z -> x", standardIDs},
		{"a rule depends on itself", [][]string{{"s", "s"}}, "rules form a cycle: s -> s", standardIDs},
		{"a prerequisite in neither", [][]string{{"a"}, {"b", "ghost"}}, `rule b: prerequisite "ghost" is not registered`, standardIDs},
		{"already registered", [][]string{{"a"}, {"price"}}, "rule price already registered", standardIDs},
		{"twice in the batch", [][]string{{"a"}, {"a"}}, "rule a appears twice in the batch", standardIDs},
		{"an empty batch", nil, "<nil>", standardIDs},
	}
	for _, c := range cases {
		v := standard(t)
		var batch []rules.Rule
		for _, r := range c.batch {
			batch = append(batch, &rules.QuantityRule{Base: rules.Base{RuleID: r[0], DependsOn: r[1:]}})
		}
		err := v.RegisterAll(batch...)
		if got := fmt.Sprint(err); got != c.wantErr {
			t.Errorf("%s: err = %s, want %s", c.name, got, c.wantErr)
		}
		for _, r := range c.batch {
			if got := fmt.Sprint(v.Prereqs(r[0])); err == nil && got != fmt.Sprint(r[1:]) {
				t.Errorf("%s: %s prereqs = %s, want %v", c.name, r[0], got, r[1:])
			}
		}
		if ids := fmt.Sprint(v.RuleIDs()); ids != c.wantIDs || v.dag.Len() != len(v.RuleIDs()) {
			t.Errorf("%s: rules = %s with %d graph nodes, want %s", c.name, ids, v.dag.Len(), c.wantIDs)
		}
		if rep, err := v.Validate(context.Background(), usOrder(item("A", "toys", 1500))); err != nil || !rep.Valid {
			t.Errorf("%s: a valid order afterwards: %v\n%s", c.name, err, rep)
		}
	}
}

func TestValidateLevelWithoutRaces(t *testing.T) {
	v := New()
	must(t, v.Register(&rules.QuantityRule{Base: rules.Base{RuleID: "quantity"}}))
	for i := 0; i < 20; i++ { // 20 rules in one level, all running at once
		must(t, v.Register(&rules.QuantityRule{Base: rules.Base{RuleID: fmt.Sprintf("r%02d", i), DependsOn: []string{"quantity"}}}))
	}
	for run := 0; run < 50; run++ {
		rep, err := v.Validate(context.Background(), usOrder(item("A", "toys", 1500)))
		must(t, err)
		if !rep.Valid || len(rep.Results) != 21 {
			t.Fatalf("run %d: valid = %v with %d results, want true with 21\n%s", run, rep.Valid, len(rep.Results), rep)
		}
	}
}

func TestRunTurnsPanicIntoError(t *testing.T) {
	// A nil order makes QuantityRule.Check panic on o.Items. Before the fix this crashed the test binary.
	rule := &rules.QuantityRule{Base: rules.Base{RuleID: "quantity"}}
	got := New().run(context.Background(), rule, nil)
	if got.RuleID != "quantity" || got.Status != rules.Error || len(got.Messages) != 1 ||
		!strings.HasPrefix(got.Messages[0], "panic: runtime error: invalid memory address") {
		t.Fatalf("run() = %+v, want an ERROR for quantity with the panic's message", got)
	}
}
