"""Pure business rules. Imports nothing from ports or adapters (see .importlinter)."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Order:
    order_id: str
    unit_price_cents: int
    quantity: int


def total_cents(order: Order) -> int:
    """The order's total in cents; a non-positive quantity or negative price is an error."""
    if order.quantity <= 0 or order.unit_price_cents < 0:
        raise ValueError("quantity must be positive and the price non-negative")
    return order.unit_price_cents * order.quantity
