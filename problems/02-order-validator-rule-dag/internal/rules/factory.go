package rules

import (
	"fmt"
	"strings"

	"ordercheck/internal/money"
)

// Spec is one rule entry from the rules config file.
type Spec struct {
	ID        string         `json:"id"`
	Type      string         `json:"type"`
	DependsOn []string       `json:"depends_on"`
	Params    map[string]any `json:"params"`
}

// Build constructs a rule from its spec.
func Build(s Spec) (Rule, error) {
	if s.ID == "" {
		return nil, fmt.Errorf("rule with type %q has no id", s.Type)
	}
	p := params(s.Params)
	base := Base{RuleID: s.ID, DependsOn: s.DependsOn}
	switch s.Type {
	case "prohibited_items":
		byCountry := map[string][]string{}
		for c, v := range p.mapOf("by_country") {
			byCountry[c] = asStrings(v)
		}
		return NewProhibitedItemsRule(s.ID, s.DependsOn, p.strings("categories"), p.strings("skus"), p.strings("title_keywords"), byCountry), nil
	case "price_range":
		return &PriceRangeRule{
			Base:        base,
			MinItemUSD:  money.Money(p.num("min_item_usd_cents")),
			MaxItemUSD:  money.Money(p.num("max_item_usd_cents")),
			MaxOrderUSD: money.Money(p.num("max_order_usd_cents")),
		}, nil
	case "address":
		ships := map[string]bool{}
		for _, c := range p.strings("ships_to") {
			ships[strings.ToUpper(c)] = true
		}
		return &AddressRule{Base: base, ShipsTo: ships, NoPOBoxCategory: toSet(p.strings("no_po_box_categories"))}, nil
	case "quantity":
		return &QuantityRule{Base: base, MaxLines: int(p.num("max_lines")), MaxPerSKU: int(p.num("max_per_sku"))}, nil
	default:
		return nil, fmt.Errorf("rule %s: unknown type %q", s.ID, s.Type)
	}
}

type params map[string]any

func (p params) num(k string) float64 {
	if v, ok := p[k].(float64); ok {
		return v
	}
	return 0
}

func (p params) strings(k string) []string { return asStrings(p[k]) }

func (p params) mapOf(k string) map[string]any {
	if m, ok := p[k].(map[string]any); ok {
		return m
	}
	return nil
}

func asStrings(v any) []string {
	arr, _ := v.([]any)
	out := make([]string, 0, len(arr))
	for _, x := range arr {
		if s, ok := x.(string); ok {
			out = append(out, s)
		}
	}
	return out
}
