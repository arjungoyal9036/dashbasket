from datetime import datetime, timezone

from fastapi import APIRouter

from ..database import connection

router = APIRouter(prefix="/notifications", tags=["notifications"])


def record_order_notification(order_id: str) -> None:
    with connection("notifications") as database:
        database.execute(
            "INSERT INTO notifications (order_id, message, created_at) VALUES (?, ?, ?)",
            (order_id, f"Your DashBasket order {order_id} is on its way!", datetime.now(timezone.utc).isoformat()),
        )


@router.get("")
def list_notifications():
    with connection("notifications") as database:
        rows = database.execute(
            "SELECT id, order_id, message, created_at FROM notifications ORDER BY id DESC LIMIT 50"
        ).fetchall()
    return [dict(row) for row in rows]
