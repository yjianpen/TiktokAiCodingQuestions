package config

import (
	"fmt"
	"os"
	"path/filepath"
	"testing"
)

func TestLoad(t *testing.T) {
	const quantity = `{"id": "quantity", "type": "quantity"}`
	cases := []struct {
		name, rules string // the "rules" array of the file
		wantErr     string // after "<path>: "; "" for success
		wantIDs     string
	}{
		{"prerequisites first", `[` + quantity + `, {"id": "price", "type": "price_range", "depends_on": ["quantity"]}]`,
			"", "[price quantity]"},
		{"any order", `[{"id": "price", "type": "price_range", "depends_on": ["quantity"]}, ` + quantity + `]`,
			"", "[price quantity]"},
		{"a cycle", `[{"id": "a", "type": "quantity", "depends_on": ["b"]}, {"id": "b", "type": "quantity", "depends_on": ["a"]}]`,
			"rules form a cycle: a -> b -> a", ""},
		{"a missing prerequisite", `[` + quantity + `, {"id": "price", "type": "price_range", "depends_on": ["fx"]}]`,
			`rule price: prerequisite "fx" is not registered`, ""},
		{"an unknown type", `[` + quantity + `, {"id": "tax", "type": "vat"}]`, `rule tax: unknown type "vat"`, ""},
	}
	for _, c := range cases {
		path := filepath.Join(t.TempDir(), "rules.json")
		if err := os.WriteFile(path, []byte(`{"version": 1, "rules": `+c.rules+`}`), 0o644); err != nil {
			t.Fatal(err)
		}
		v, err := Load(path)
		if c.wantErr != "" {
			if want := path + ": " + c.wantErr; fmt.Sprint(err) != want || v != nil {
				t.Errorf("%s: Load = %v, %v; want nil, %s", c.name, v, err, want)
			}
		} else if err != nil || fmt.Sprint(v.RuleIDs()) != c.wantIDs || fmt.Sprint(v.Prereqs("price")) != "[quantity]" {
			t.Errorf("%s: err = %v, want rules %s with price after quantity", c.name, err, c.wantIDs)
		}
	}
	if v, err := Load("../../testdata/rules.json"); err != nil || fmt.Sprint(v.Prereqs("price")) != "[prohibited]" {
		t.Errorf("testdata/rules.json: err = %v", err)
	}
}
