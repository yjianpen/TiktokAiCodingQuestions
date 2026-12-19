package money

import (
	"math"
	"testing"
)

func TestToUSDCents(t *testing.T) {
	cases := []struct {
		name    string
		amount  Money
		c       Currency
		want    Money
		wantErr bool
	}{
		{"USD is unchanged", 1299, USD, 1299, false},
		{"EUR, 2 decimals: €10.00", 1000, EUR, 1080, false},
		{"GBP, 2 decimals: £189.00", 18900, GBP, 24003, false},
		{"JPY, 0 decimals: ¥9,800 (order JP-2001)", 9800, JPY, 6566, false},
		{"VND, 0 decimals: ₫65,000,000 (order VN-3001)", 65000000, VND, 260000, false},
		{"IDR, 2 decimals: Rp150,000.00", 15000000, IDR, 945, false},
		{"half a cent rounds up: £0.50 is 63.5¢", 50, GBP, 64, false},
		{"over half a cent rounds up: ¥1 is 0.67¢", 1, JPY, 1, false},
		{"under half a cent rounds down: 1p is 1.27¢", 1, GBP, 1, false},
		{"negative half a cent rounds away from zero", -50, GBP, -64, false},
		{"unknown currency", 100, Currency("CHF"), 0, true},
		{"overflow is an error, not a wrong number", math.MaxInt64 / 1000, GBP, 0, true},
		{"negative overflow is an error", math.MinInt64, USD, 0, true},
	}
	for _, tc := range cases {
		got, err := ToUSDCents(tc.amount, tc.c)
		if (err != nil) != tc.wantErr || got != tc.want {
			t.Errorf("%s: ToUSDCents(%d, %s) = %d, %v; want %d, error %v", tc.name, tc.amount, tc.c, got, err, tc.want, tc.wantErr)
		}
	}
}
