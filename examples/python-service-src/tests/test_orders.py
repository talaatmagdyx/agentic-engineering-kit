import sqlite3

import pytest

from orders.adapters import SqliteOrderStore
from orders.domain import Order, total_cents
from orders.ports import OrderStore


def test_total_is_price_times_quantity():
    assert total_cents(Order("a", 250, 3)) == 750


@pytest.mark.parametrize("order", [Order("a", 250, 0), Order("a", -1, 1)])
def test_invalid_orders_are_rejected(order):
    with pytest.raises(ValueError):
        total_cents(order)


def test_store_round_trip():
    store: OrderStore = SqliteOrderStore(sqlite3.connect(":memory:"))
    assert store.get("a") is None
    store.save(Order("a", 250, 3))
    assert store.get("a") == Order("a", 250, 3)
