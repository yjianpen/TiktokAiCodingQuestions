// Package order defines the order model shared by every rule.
package order

import (
	"encoding/json"
	"fmt"
	"os"
	"time"

	"ordercheck/internal/money"
)

// Address is a shipping destination.
type Address struct {
	Name       string `json:"name"`
	Line1      string `json:"line1"`
	Line2      string `json:"line2,omitempty"`
	City       string `json:"city"`
	Region     string `json:"region,omitempty"`
	PostalCode string `json:"postal_code"`
	Country    string `json:"country"` // ISO 3166-1 alpha-2
}

// LineItem is one SKU on an order.
type LineItem struct {
	SKU       string      `json:"sku"`
	Title     string      `json:"title"`
	Category  string      `json:"category"`
	Quantity  int         `json:"quantity"`
	UnitPrice money.Money `json:"unit_price"` // minor units of Order.Currency
	SellerID  string      `json:"seller_id"`
}

// Order is what the checkout service sends us.
type Order struct {
	ID             string         `json:"id"`
	CustomerID     string         `json:"customer_id"`
	AccountAgeDays int            `json:"account_age_days"`
	Currency       money.Currency `json:"currency"`
	ShipTo         Address        `json:"ship_to"`
	Items          []LineItem     `json:"items"`
	CreatedAt      time.Time      `json:"created_at"`
}

// Subtotal is the sum of quantity * unit price, in the order's currency.
func (o *Order) Subtotal() money.Money {
	var total money.Money
	for _, it := range o.Items {
		total += it.UnitPrice * money.Money(it.Quantity)
	}
	return total
}

// Categories returns the distinct item categories on the order.
func (o *Order) Categories() map[string]bool {
	out := make(map[string]bool, len(o.Items))
	for _, it := range o.Items {
		out[it.Category] = true
	}
	return out
}

// LoadFile reads a JSON array of orders.
func LoadFile(path string) ([]Order, error) {
	data, err := os.ReadFile(path)
	if err != nil {
		return nil, err
	}
	var orders []Order
	if err := json.Unmarshal(data, &orders); err != nil {
		return nil, fmt.Errorf("parse %s: %w", path, err)
	}
	return orders, nil
}
