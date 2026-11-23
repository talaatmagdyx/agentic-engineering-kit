// Package orders prices an order: one pure function, no input or output.
package orders

import "errors"

// ErrQuantity is returned for an order of no items.
var ErrQuantity = errors.New("quantity must be positive")

// TotalCents is what an order of quantity items at unitPriceCents each costs.
func TotalCents(unitPriceCents, quantity int) (int, error) {
	if quantity <= 0 {
		return 0, ErrQuantity
	}
	return unitPriceCents * quantity, nil
}
