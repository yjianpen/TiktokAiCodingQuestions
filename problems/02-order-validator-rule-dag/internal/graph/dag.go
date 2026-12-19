// Package graph is a small directed graph used to order validation rules.
// An edge prereq -> dependent means "prereq must run before dependent".
package graph

import (
	"errors"
	"sort"
)

// ErrCycle is returned by TopoLevels when the graph is not acyclic.
var ErrCycle = errors.New("graph: cycle detected")

// DAG is not safe for concurrent use; callers synchronize.
type DAG struct {
	nodes map[string]bool
	out   map[string]map[string]bool // prereq -> dependents
	in    map[string]map[string]bool // dependent -> prereqs
}

// New returns an empty graph.
func New() *DAG {
	return &DAG{
		nodes: map[string]bool{},
		out:   map[string]map[string]bool{},
		in:    map[string]map[string]bool{},
	}
}

// AddNode adds a node. Adding an existing node is a no-op.
func (g *DAG) AddNode(id string) {
	if g.nodes[id] {
		return
	}
	g.nodes[id] = true
	g.out[id] = map[string]bool{}
	g.in[id] = map[string]bool{}
}

// AddEdge records that prereq must run before dependent. Missing nodes are created.
func (g *DAG) AddEdge(prereq, dependent string) {
	g.AddNode(prereq)
	g.AddNode(dependent)
	g.out[prereq][dependent] = true
	g.in[dependent][prereq] = true
}

// RemoveNode deletes a node and every edge touching it.
func (g *DAG) RemoveNode(id string) {
	if !g.nodes[id] {
		return
	}
	for dep := range g.out[id] {
		delete(g.in[dep], id)
	}
	for pre := range g.in[id] {
		delete(g.out[pre], id)
	}
	delete(g.nodes, id)
	delete(g.out, id)
	delete(g.in, id)
}

// RemoveNodeReconnect deletes a node like RemoveNode, but first links each of its
// prerequisites to each of its dependents, so the order that ran through it survives.
// Edges are sets, so a link that already exists is not added twice, and no cycle can
// appear: each new edge p -> d stands in for the path p -> id -> d that was already there.
func (g *DAG) RemoveNodeReconnect(id string) {
	for pre := range g.in[id] {
		for dep := range g.out[id] {
			g.AddEdge(pre, dep)
		}
	}
	g.RemoveNode(id)
}

// Has reports whether id is a node.
func (g *DAG) Has(id string) bool { return g.nodes[id] }

// Len is the number of nodes.
func (g *DAG) Len() int { return len(g.nodes) }

// Prereqs returns the direct prerequisites of id, sorted.
func (g *DAG) Prereqs(id string) []string { return sortedKeys(g.in[id]) }

// Dependents returns the nodes that directly depend on id, sorted.
func (g *DAG) Dependents(id string) []string { return sortedKeys(g.out[id]) }

// TopoLevels groups nodes into levels: every node's prerequisites are in
// earlier levels, so nodes in the same level can run concurrently.
func (g *DAG) TopoLevels() ([][]string, error) {
	indeg := make(map[string]int, len(g.nodes))
	for id := range g.nodes {
		indeg[id] = len(g.in[id])
	}
	var current []string
	for id, d := range indeg {
		if d == 0 {
			current = append(current, id)
		}
	}
	var levels [][]string
	seen := 0
	for len(current) > 0 {
		sort.Strings(current)
		levels = append(levels, current)
		seen += len(current)
		var next []string
		for _, id := range current {
			for dep := range g.out[id] {
				indeg[dep]--
				if indeg[dep] == 0 {
					next = append(next, dep)
				}
			}
		}
		current = next
	}
	if seen != len(g.nodes) {
		return levels, ErrCycle
	}
	return levels, nil
}

// FindCycle returns one cycle as a path along the edges that starts and ends at the same
// node, beginning with its alphabetically first node, such as [a b a]; nil if there is
// none. Every node TopoLevels leaves out has a prerequisite that was also left out, so
// walking back through those from any of them must reach a node twice: that loop is a
// cycle. O(V+E), with no recursion.
func (g *DAG) FindCycle() []string {
	levels, err := g.TopoLevels()
	if err == nil {
		return nil
	}
	left := make(map[string]bool, len(g.nodes))
	for id := range g.nodes {
		left[id] = true
	}
	for _, level := range levels {
		for _, id := range level {
			delete(left, id)
		}
	}
	at, seen, walk := sortedKeys(left)[0], map[string]int{}, []string{}
	for {
		if i, ok := seen[at]; ok {
			walk = walk[i:] // the loop, backwards: each node is a dependent of the next
			break
		}
		seen[at], walk = len(walk), append(walk, at)
		for _, p := range g.Prereqs(at) {
			if left[p] {
				at = p
				break
			}
		}
	}
	first := 0
	for i := range walk {
		if walk[i] < walk[first] {
			first = i
		}
	}
	cycle := make([]string, 0, len(walk)+1)
	for i := 0; i <= len(walk); i++ { // forwards from the first node, back to it
		cycle = append(cycle, walk[(first-i+len(walk))%len(walk)])
	}
	return cycle
}

func sortedKeys(m map[string]bool) []string {
	out := make([]string, 0, len(m))
	for k := range m {
		out = append(out, k)
	}
	sort.Strings(out)
	return out
}
