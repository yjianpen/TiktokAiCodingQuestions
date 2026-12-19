package rules

import (
	"context"
	"fmt"
	"strings"

	"ordercheck/internal/order"
)

// ProhibitedItemsRule rejects orders containing banned SKUs or categories,
// globally or for the destination country.
type ProhibitedItemsRule struct {
	Base
	Categories   map[string]bool            // banned everywhere
	SKUs         map[string]bool            // banned everywhere
	ByCountry    map[string]map[string]bool // country -> banned categories
	TitleKeyword []string                   // case-insensitive substrings
}

func NewProhibitedItemsRule(id string, deps []string, categories, skus, keywords []string, byCountry map[string][]string) *ProhibitedItemsRule {
	r := &ProhibitedItemsRule{
		Base:       Base{RuleID: id, DependsOn: deps},
		Categories: toSet(categories),
		SKUs:       toSet(skus),
		ByCountry:  map[string]map[string]bool{},
	}
	for c, cats := range byCountry {
		r.ByCountry[strings.ToUpper(c)] = toSet(cats)
	}
	for _, k := range keywords {
		r.TitleKeyword = append(r.TitleKeyword, strings.ToLower(k))
	}
	return r
}

func (r *ProhibitedItemsRule) Check(_ context.Context, o *order.Order) Result {
	var msgs []string
	local := r.ByCountry[strings.ToUpper(o.ShipTo.Country)]
	for _, it := range o.Items {
		switch {
		case r.SKUs[it.SKU]:
			msgs = append(msgs, fmt.Sprintf("sku %s is prohibited", it.SKU))
		case r.Categories[it.Category]:
			msgs = append(msgs, fmt.Sprintf("category %q is prohibited", it.Category))
		case local[it.Category]:
			msgs = append(msgs, fmt.Sprintf("category %q cannot ship to %s", it.Category, o.ShipTo.Country))
		default:
			title := strings.ToLower(it.Title)
			for _, k := range r.TitleKeyword {
				if strings.Contains(title, k) {
					msgs = append(msgs, fmt.Sprintf("title of %s mentions %q", it.SKU, k))
					break
				}
			}
		}
	}
	if len(msgs) > 0 {
		return r.failAll(msgs)
	}
	return r.pass()
}

func toSet(xs []string) map[string]bool {
	m := make(map[string]bool, len(xs))
	for _, x := range xs {
		m[x] = true
	}
	return m
}
