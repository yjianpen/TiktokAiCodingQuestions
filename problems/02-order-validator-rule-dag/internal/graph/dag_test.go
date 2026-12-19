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
