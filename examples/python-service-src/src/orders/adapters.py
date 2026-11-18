"""SQLite implementation of the OrderStore port."""

import sqlite3

from orders.domain import Order


class SqliteOrderStore:
    def __init__(self, connection: sqlite3.Connection) -> None:
        self._connection = connection
        connection.execute(
            "CREATE TABLE IF NOT EXISTS orders (order_id TEXT PRIMARY KEY, unit_price_cents INTEGER, quantity INTEGER)"
        )

    def save(self, order: Order) -> None:
        self._connection.execute(
            "INSERT OR REPLACE INTO orders VALUES (?, ?, ?)",
            (order.order_id, order.unit_price_cents, order.quantity),
        )

    def get(self, order_id: str) -> Order | None:
        row = self._connection.execute(
            "SELECT order_id, unit_price_cents, quantity FROM orders WHERE order_id = ?", (order_id,)
        ).fetchone()
        return Order(*row) if row else None
