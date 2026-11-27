import json
from datetime import datetime, timezone
from uuid import uuid4

from fastapi import APIRouter, BackgroundTasks, HTTPException, Path

from ..database import connection
from ..schemas import OrderCreate
from .cart import get_cart
from .notifications import record_order_notification
from .payments import authorize_payment

router = APIRouter(prefix="/orders", tags=["orders"])
DELIVERY_FEE = 25
FREE_DELIVERY_THRESHOLD = 299


def serialize_order(row) -> dict:
    order = dict(row)
    order["items"] = json.loads(order["items"])
    return order


@router.post("", status_code=201)
def create_order(order: OrderCreate, background_tasks: BackgroundTasks):
    cart = get_cart(order.cart_id)
    if not cart["items"]:
        raise HTTPException(status_code=400, detail="Your cart is empty")

    subtotal = cart["subtotal"]
    delivery_fee = 0 if subtotal >= FREE_DELIVERY_THRESHOLD else DELIVERY_FEE
    order_id = f"DB{uuid4().hex[:8].upper()}"
    created_at = datetime.now(timezone.utc).isoformat()
    with connection("orders") as database:
        database.execute(
            """INSERT INTO orders
               (id, cart_id, status, subtotal, delivery_fee, total, address, items, created_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                order_id, order.cart_id, "payment_pending", subtotal, delivery_fee,
                subtotal + delivery_fee, order.address.strip(),
                json.dumps(cart["items"]), created_at,
            ),
        )

    try:
        authorize_payment(order_id, subtotal + delivery_fee, order.payment_method)
    except Exception:
        with connection("orders") as database:
            database.execute("UPDATE orders SET status = ? WHERE id = ?", ("payment_failed", order_id))
        raise

    with connection("orders") as database:
        database.execute("UPDATE orders SET status = ? WHERE id = ?", ("confirmed", order_id))
    with connection("cart") as database:
        database.execute("DELETE FROM cart_items WHERE cart_id = ?", (order.cart_id,))

    background_tasks.add_task(record_order_notification, order_id)
    return get_order(order_id)


def get_order(order_id: str) -> dict:
    with connection("orders") as database:
        row = database.execute("SELECT * FROM orders WHERE id = ?", (order_id,)).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Order not found")
    return serialize_order(row)


@router.get("")
def list_orders():
    with connection("orders") as database:
        rows = database.execute("SELECT * FROM orders ORDER BY created_at DESC LIMIT 50").fetchall()
    return [serialize_order(row) for row in rows]


@router.get("/{order_id}")
def read_order(order_id: str = Path(min_length=1, max_length=40)):
    return get_order(order_id)
