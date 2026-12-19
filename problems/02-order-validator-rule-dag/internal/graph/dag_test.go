package graph

import (
	"reflect"
	"testing"
)

func TestTopoLevels(t *testing.T) {
	g := New()
	g.AddEdge("a", "b")
	g.AddEdge("a", "c")
	g.AddEdge("b", "d")
	g.AddEdge("c", "d")
	levels, err := g.TopoLevels()
	if err != nil {
		t.Fatal(err)
	}
	want := [][]string{{"a"}, {"b", "c"}, {"d"}}
	if !reflect.DeepEqual(levels, want) {
		t.Fatalf("levels = %v, want %v", levels, want)
	}
}

func TestCycleReported(t *testing.T) {
	g := New()
	g.AddEdge("a", "b")
	g.AddEdge("b", "a")
	if _, err := g.TopoLevels(); err != ErrCycle {
		t.Fatalf("err = %v, want ErrCycle", err)
	}
}

func TestRemoveNodeDropsEdges(t *testing.T) {
	g := New()
	g.AddEdge("a", "b")
	g.RemoveNode("a")
	if g.Has("a") || len(g.Prereqs("b")) != 0 {
		t.Fatalf("a still present or still a prereq of b")
	}
}

func TestRemoveNodeReconnect(t *testing.T) {
	cases := []struct {
		name   string
		edges  [][2]string // prereq, dependent
		remove string
		want   map[string][]string // every node left -> its prereqs
	}{
		{"no prerequisites: dependents just lose the edge", [][2]string{{"x", "b"}, {"x", "c"}}, "x",
			map[string][]string{"b": {}, "c": {}}},
		{"several dependents each inherit the prerequisite", [][2]string{{"a", "x"}, {"x", "b"}, {"x", "c"}}, "x",
			map[string][]string{"a": {}, "b": {"a"}, "c": {"a"}}},
		{"an inherited prerequisite already there is not doubled", [][2]string{{"a", "x"}, {"x", "b"}, {"a", "b"}}, "x",
			map[string][]string{"a": {}, "b": {"a"}}},
		{"several prerequisites and dependents: every pair", [][2]string{{"a", "x"}, {"b", "x"}, {"x", "c"}, {"x", "d"}}, "x",
			map[string][]string{"a": {}, "b": {}, "c": {"a", "b"}, "d": {"a", "b"}}},
		{"testdata/rules.json without prohibited", [][2]string{{"quantity", "address"}, {"quantity", "prohibited"}, {"prohibited", "price"}}, "prohibited",
			map[string][]string{"quantity": {}, "address": {"quantity"}, "price": {"quantity"}}},
		{"a missing node changes nothing", [][2]string{{"a", "b"}}, "x",
			map[string][]string{"a": {}, "b": {"a"}}},
	}
	for _, c := range cases {
		g := New()
		for _, e := range c.edges {
			g.AddEdge(e[0], e[1])
		}
		g.RemoveNodeReconnect(c.remove)
		got, prereqs, dependents := map[string][]string{}, 0, 0
		for _, id := range sortedKeys(g.nodes) {
			got[id] = g.Prereqs(id)
			prereqs, dependents = prereqs+len(g.Prereqs(id)), dependents+len(g.Dependents(id))
		}
		if !reflect.DeepEqual(got, c.want) || prereqs != dependents {
			t.Errorf("%s: prereqs = %v (%d in, %d out), want %v", c.name, got, prereqs, dependents, c.want)
		}
		if _, err := g.TopoLevels(); err != nil {
			t.Errorf("%s: %v", c.name, err)
		}
	}
}
