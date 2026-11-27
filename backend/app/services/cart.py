from fastapi import APIRouter, HTTPException, Path

from ..database import connection
from ..schemas import CartItemCreate, CartItemUpdate
from .catalog import get_product

router = APIRouter(prefix="/cart", tags=["cart"])


def get_cart(cart_id: str) -> dict:
    with connection("cart") as database:
        rows = database.execute(
            "SELECT product_id, quantity FROM cart_items WHERE cart_id = ? ORDER BY product_id",
            (cart_id,),
        ).fetchall()

    items = []
    for row in rows:
        product = get_product(row["product_id"])
        quantity = row["quantity"]
        items.append({**product, "quantity": quantity, "line_total": product["price"] * quantity})
    subtotal = sum(item["line_total"] for item in items)
    return {
        "cart_id": cart_id,
        "items": items,
        "item_count": sum(item["quantity"] for item in items),
        "subtotal": subtotal,
    }


@router.get("/{cart_id}")
def read_cart(cart_id: str = Path(min_length=1, max_length=80)):
    return get_cart(cart_id)


@router.post("/{cart_id}/items")
def add_item(item: CartItemCreate, cart_id: str = Path(min_length=1, max_length=80)):
    product = get_product(item.product_id)
    with connection("cart") as database:
        existing = database.execute(
            "SELECT quantity FROM cart_items WHERE cart_id = ? AND product_id = ?",
            (cart_id, item.product_id),
        ).fetchone()
        quantity = (existing["quantity"] if existing else 0) + item.quantity
        if quantity > min(product["stock"], 20):
            raise HTTPException(status_code=409, detail="Requested quantity exceeds available stock")
        database.execute(
            """INSERT INTO cart_items (cart_id, product_id, quantity) VALUES (?, ?, ?)
               ON CONFLICT(cart_id, product_id) DO UPDATE SET quantity = excluded.quantity""",
            (cart_id, item.product_id, quantity),
        )
    return get_cart(cart_id)


@router.patch("/{cart_id}/items/{product_id}")
def update_item(
    item: CartItemUpdate,
    cart_id: str = Path(min_length=1, max_length=80),
    product_id: int = Path(gt=0),
):
    if item.quantity:
        product = get_product(product_id)
        if item.quantity > min(product["stock"], 20):
            raise HTTPException(status_code=409, detail="Requested quantity exceeds available stock")
    with connection("cart") as database:
        if item.quantity == 0:
            database.execute(
                "DELETE FROM cart_items WHERE cart_id = ? AND product_id = ?",
                (cart_id, product_id),
            )
        else:
            database.execute(
                """INSERT INTO cart_items (cart_id, product_id, quantity) VALUES (?, ?, ?)
                   ON CONFLICT(cart_id, product_id) DO UPDATE SET quantity = excluded.quantity""",
                (cart_id, product_id, item.quantity),
            )
    return get_cart(cart_id)


@router.delete("/{cart_id}/items/{product_id}")
def remove_item(
    cart_id: str = Path(min_length=1, max_length=80),
    product_id: int = Path(gt=0),
):
    with connection("cart") as database:
        database.execute(
            "DELETE FROM cart_items WHERE cart_id = ? AND product_id = ?",
            (cart_id, product_id),
        )
    return get_cart(cart_id)
