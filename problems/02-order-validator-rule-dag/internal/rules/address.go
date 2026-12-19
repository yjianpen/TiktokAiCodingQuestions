package rules

import (
	"context"
	"regexp"
	"strings"

	"ordercheck/internal/order"
)

var postalPatterns = map[string]*regexp.Regexp{
	"US": regexp.MustCompile(`^\d{5}(-\d{4})?$`),
	"GB": regexp.MustCompile(`^[A-Z]{1,2}\d[A-Z\d]? ?\d[A-Z]{2}$`),
	"JP": regexp.MustCompile(`^\d{3}-?\d{4}$`),
	"ID": regexp.MustCompile(`^\d{5}$`),
	"VN": regexp.MustCompile(`^\d{6}$`),
	"DE": regexp.MustCompile(`^\d{5}$`),
}

var poBox = regexp.MustCompile(`(?i)\bp\.?\s*o\.?\s*box\b`)

// AddressRule checks the shipping address is complete and deliverable.
type AddressRule struct {
	Base
	ShipsTo         map[string]bool // supported destination countries
	NoPOBoxCategory map[string]bool // categories carriers won't deliver to a PO box
}

func (r *AddressRule) Check(_ context.Context, o *order.Order) Result {
	a := o.ShipTo
	var msgs []string
	country := strings.ToUpper(a.Country)
	if country == "" {
		return r.fail("missing country")
	}
	if !r.ShipsTo[country] {
		return r.fail("we do not ship to %s", country)
	}
	if strings.TrimSpace(a.Line1) == "" || strings.TrimSpace(a.City) == "" {
		msgs = append(msgs, "address line1 and city are required")
	}
	if re, ok := postalPatterns[country]; ok && !re.MatchString(strings.ToUpper(a.PostalCode)) {
		msgs = append(msgs, "postal code "+a.PostalCode+" is not valid for "+country)
	}
	if poBox.MatchString(a.Line1 + " " + a.Line2) {
		for cat := range o.Categories() {
			if r.NoPOBoxCategory[cat] {
				msgs = append(msgs, "category "+cat+" cannot ship to a PO box")
			}
		}
	}
	if len(msgs) > 0 {
		return r.failAll(msgs)
	}
	return r.pass()
}
