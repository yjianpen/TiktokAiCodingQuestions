package rules

import (
	"fmt"
	"math"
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
	case "new_account_limit":
		// JSON numbers arrive as float64. Both must be present, whole and non-negative, so a
		// typo can't silently become a limit of 0 or a fraction of a cent.
		days, okDays := s.Params["min_account_age_days"].(float64)
		cents, okCents := s.Params["max_order_usd_cents"].(float64)
		if !okDays || !okCents || days != math.Trunc(days) || cents != math.Trunc(cents) || days < 0 || cents < 0 {
			return nil, fmt.Errorf("rule %s: new_account_limit needs whole, non-negative min_account_age_days and max_order_usd_cents", s.ID)
		}
		return &NewAccountLimitRule{Base: base, MinAccountAgeDays: int(days), MaxOrderUSD: money.Money(cents)}, nil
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
