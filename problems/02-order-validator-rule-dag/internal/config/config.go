// Package config loads the rule set from JSON and builds a validator.
package config

import (
	"encoding/json"
	"fmt"
	"os"

	"ordercheck/internal/rules"
	"ordercheck/internal/validator"
)

// File is the on-disk rules config.
type File struct {
	Version int          `json:"version"`
	Rules   []rules.Spec `json:"rules"`
}

// Load reads a rules file and registers every rule, in file order.
func Load(path string) (*validator.Validator, error) {
	data, err := os.ReadFile(path)
	if err != nil {
		return nil, err
	}
	var f File
	if err := json.Unmarshal(data, &f); err != nil {
		return nil, fmt.Errorf("parse %s: %w", path, err)
	}
	if f.Version != 1 {
		return nil, fmt.Errorf("%s: unsupported config version %d", path, f.Version)
	}
	v := validator.New()
	for _, spec := range f.Rules {
		r, err := rules.Build(spec)
		if err != nil {
			return nil, err
		}
		if err := v.Register(r); err != nil {
			return nil, err
		}
	}
	return v, nil
}
