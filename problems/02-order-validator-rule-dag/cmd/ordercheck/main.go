// Command ordercheck validates a file of orders against a rules config.
//
//	go run ./cmd/ordercheck -rules testdata/rules.json -orders testdata/orders.json
package main

import (
	"context"
	"encoding/json"
	"flag"
	"fmt"
	"os"

	"ordercheck/internal/config"
	"ordercheck/internal/order"
)

func main() {
	rulesPath := flag.String("rules", "testdata/rules.json", "rules config")
	ordersPath := flag.String("orders", "testdata/orders.json", "orders to validate")
	asJSON := flag.Bool("json", false, "print reports as JSON")
	flag.Parse()

	v, err := config.Load(*rulesPath)
	if err != nil {
		fmt.Fprintln(os.Stderr, "load rules:", err)
		os.Exit(2)
	}
	orders, err := order.LoadFile(*ordersPath)
	if err != nil {
		fmt.Fprintln(os.Stderr, "load orders:", err)
		os.Exit(2)
	}

	invalid := 0
	for i := range orders {
		rep, err := v.Validate(context.Background(), &orders[i])
		if err != nil {
			fmt.Fprintf(os.Stderr, "order %s: %v\n", orders[i].ID, err)
			invalid++
			continue
		}
		if !rep.Valid {
			invalid++
		}
		if *asJSON {
			out, _ := json.Marshal(rep)
			fmt.Println(string(out))
		} else {
			fmt.Print(rep)
		}
	}
	fmt.Printf("\n%d orders, %d invalid\n", len(orders), invalid)
}
