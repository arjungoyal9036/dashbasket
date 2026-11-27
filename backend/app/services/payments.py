from datetime import datetime, timezone
from uuid import uuid4

from ..database import connection


def authorize_payment(order_id: str, amount: int, method: str) -> dict:
    payment = {
        "id": f"pay_{uuid4().hex[:12]}",
        "order_id": order_id,
        "amount": amount,
        "method": method,
        "status": "authorized",
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    with connection("payments") as database:
        database.execute(
            """INSERT INTO payments (id, order_id, amount, method, status, created_at)
               VALUES (:id, :order_id, :amount, :method, :status, :created_at)""",
            payment,
        )
    return payment
