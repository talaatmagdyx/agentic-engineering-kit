"""What the application needs from storage, stated without naming a database."""

from typing import Protocol

from orders.domain import Order


class OrderStore(Protocol):
    def save(self, order: Order) -> None: ...

    def get(self, order_id: str) -> Order | None: ...
