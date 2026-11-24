package orders

import (
	"errors"
	"testing"
)

func TestTotalCents(t *testing.T) {
	got, err := TotalCents(250, 3)
	if err != nil || got != 750 {
		t.Fatalf("TotalCents(250, 3) = %d, %v; want 750, nil", got, err)
	}
}

func TestTotalCentsRefusesNoItems(t *testing.T) {
	if _, err := TotalCents(250, 0); !errors.Is(err, ErrQuantity) {
		t.Fatalf("TotalCents(250, 0) error = %v; want ErrQuantity", err)
	}
}
