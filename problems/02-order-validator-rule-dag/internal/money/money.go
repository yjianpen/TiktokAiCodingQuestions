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

// usdPerUnit is how many US dollars one major unit of each currency buys.
// Refreshed nightly by the fx-sync job in production; static here.
var usdPerUnit = map[Currency]float64{
	USD: 1.0,
	EUR: 1.08,
	GBP: 1.27,
	JPY: 0.0067,
	IDR: 0.000063,
	VND: 0.000040,
}

// ErrUnknownCurrency is returned for currencies missing from the fx table.
type ErrUnknownCurrency struct{ Currency Currency }

func (e ErrUnknownCurrency) Error() string { return fmt.Sprintf("unknown currency %q", e.Currency) }

// ToUSDCents converts an amount to US cents, rounding to the nearest cent.
func ToUSDCents(amount Money, c Currency) (Money, error) {
	rate, ok := usdPerUnit[c]
	if !ok {
		return 0, ErrUnknownCurrency{c}
	}
	major := float64(amount) / 100.0
	return Money(math.Round(major * rate * 100.0)), nil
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
