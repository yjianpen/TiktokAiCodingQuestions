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

func TestFindCycle(t *testing.T) {
	cases := []struct {
		name  string
		edges [][2]string // prereq, dependent
		want  []string
	}{
		{"no cycle", [][2]string{{"a", "b"}, {"b", "c"}, {"a", "c"}}, nil},
		{"two rules depend on each other", [][2]string{{"b", "a"}, {"a", "b"}}, []string{"a", "b", "a"}},
		{"a rule depends on itself", [][2]string{{"a", "a"}}, []string{"a", "a"}},
		{"a prerequisite outside the cycle sorts first", [][2]string{{"a", "b"}, {"b", "c"}, {"c", "b"}}, []string{"b", "c", "b"}},
		{"a cycle with nodes before and after it", [][2]string{{"x", "c"}, {"c", "a"}, {"a", "b"}, {"b", "c"}, {"b", "y"}},
			[]string{"a", "b", "c", "a"}},
		{"two cycles: the one with the first node", [][2]string{{"d", "c"}, {"c", "d"}, {"b", "a"}, {"a", "b"}}, []string{"a", "b", "a"}},
		{"a longer cycle not starting at the walk's start", [][2]string{{"z", "m"}, {"m", "q"}, {"q", "z"}, {"q", "a"}},
			[]string{"m", "q", "z", "m"}},
	}
	for _, c := range cases {
		g := New()
		for _, e := range c.edges {
			g.AddEdge(e[0], e[1])
		}
		got := g.FindCycle()
		if !reflect.DeepEqual(got, c.want) {
			t.Errorf("%s: FindCycle() = %v, want %v", c.name, got, c.want)
		}
		for i := 1; i < len(got); i++ {
			if !g.out[got[i-1]][got[i]] {
				t.Errorf("%s: %s -> %s is not an edge", c.name, got[i-1], got[i])
			}
		}
	}
}
