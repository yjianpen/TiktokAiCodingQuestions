// Package money holds amounts as integers in a currency's minor unit and
// converts them to USD for price checks.
package money

import (
	"fmt"
	"math"
)

// Currency is an ISO 4217 code.
type Currency string

const (
	USD Currency = "USD"
	EUR Currency = "EUR"
	GBP Currency = "GBP"
	JPY Currency = "JPY"
	IDR Currency = "IDR"
	VND Currency = "VND"
)

// Money is an amount in the minor unit of its currency (cents for USD).
type Money int64

// nanoUSDPerCent is how many billionths of a US dollar make one US cent.
const nanoUSDPerCent = 10_000_000

// usdPerUnit is what one minor unit (Money 1) of each currency is worth, in billionths of a
// US dollar. Integers, so no float rounding touches money. Each currency's decimal places
// (ISO 4217) are folded in: JPY and VND have no minor unit, so Money 1 is ¥1 or ₫1; the
// others have 2 decimals, so Money 1 is one cent, penny or sen.
// Refreshed nightly by the fx-sync job in production; static here.
var usdPerUnit = map[Currency]int64{
	USD: 10_000_000, // $0.01 per cent
	EUR: 10_800_000, // $1.08 per euro, per cent
	GBP: 12_700_000, // $1.27 per pound, per penny
	JPY: 6_700_000,  // $0.0067 per yen; 0 decimals
	IDR: 630,        // $0.000063 per rupiah, per sen; 2 decimals
	VND: 40_000,     // $0.00004 per dong; 0 decimals
}

// ErrUnknownCurrency is returned for currencies missing from the fx table.
type ErrUnknownCurrency struct{ Currency Currency }

func (e ErrUnknownCurrency) Error() string { return fmt.Sprintf("unknown currency %q", e.Currency) }

// ToUSDCents converts an amount to US cents with integer arithmetic only, rounding half
// away from zero. It returns an error for an unknown currency or an amount so large that
// the product would overflow int64.
func ToUSDCents(amount Money, c Currency) (Money, error) {
	rate, ok := usdPerUnit[c]
	if !ok {
		return 0, ErrUnknownCurrency{c}
	}
	if limit := Money(math.MaxInt64 / rate); amount > limit || amount < -limit {
		return 0, fmt.Errorf("amount %d %s is too large to convert", amount, c)
	}
	nano := int64(amount) * rate
	cents, rest := nano/nanoUSDPerCent, nano%nanoUSDPerCent
	if 2*rest >= nanoUSDPerCent {
		cents++
	} else if 2*rest <= -nanoUSDPerCent {
		cents--
	}
	return Money(cents), nil
}

// FormatUSD renders US cents as "$12.34".
func FormatUSD(cents Money) string {
	sign := ""
	if cents < 0 {
		sign, cents = "-", -cents
	}
	return fmt.Sprintf("%s$%d.%02d", sign, cents/100, cents%100)
}

// Supported reports whether a currency is in the fx table.
func Supported(c Currency) bool {
	_, ok := usdPerUnit[c]
	return ok
}
