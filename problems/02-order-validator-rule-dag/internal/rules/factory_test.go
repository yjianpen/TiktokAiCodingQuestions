package rules

import (
	"encoding/json"
	"fmt"
	"os"
	"testing"
)

func TestBuildNewAccountLimit(t *testing.T) {
	// The entry in testdata/rules.json, as the config loader decodes it.
	var file struct{ Rules []Spec }
	data, err := os.ReadFile("../../testdata/rules.json")
	if err == nil {
		err = json.Unmarshal(data, &file)
	}
	if err != nil {
		t.Fatal(err)
	}
	var fromFile Spec
	for _, s := range file.Rules {
		if s.ID == "new_account_limit" {
			fromFile = s
		}
	}
	type m = map[string]any
	cases := []struct {
		name string
		spec Spec
		want string // the built rule, or the error
	}{
		{"testdata/rules.json", fromFile, "&{{new_account_limit [price]} 30 50000}"},
		{"valid", Spec{ID: "n", Type: "new_account_limit", Params: m{"min_account_age_days": 7.0, "max_order_usd_cents": 100.0}}, "&{{n []} 7 100}"},
		{"missing max", Spec{ID: "n", Type: "new_account_limit", Params: m{"min_account_age_days": 30.0}}, "error"},
		{"a string, not a number", Spec{ID: "n", Type: "new_account_limit", Params: m{"min_account_age_days": "30", "max_order_usd_cents": 50000.0}}, "error"},
		{"fraction of a cent", Spec{ID: "n", Type: "new_account_limit", Params: m{"min_account_age_days": 30.0, "max_order_usd_cents": 50000.5}}, "error"},
		{"negative days", Spec{ID: "n", Type: "new_account_limit", Params: m{"min_account_age_days": -1.0, "max_order_usd_cents": 50000.0}}, "error"},
	}
	for _, tc := range cases {
		r, err := Build(tc.spec)
		got := fmt.Sprint(r)
		if err != nil {
			got = "error"
		}
		if got != tc.want {
			t.Errorf("%s: Build() = %s (%v), want %s", tc.name, got, err, tc.want)
		}
	}
}
