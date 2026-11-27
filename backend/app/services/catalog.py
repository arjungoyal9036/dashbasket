from fastapi import APIRouter, HTTPException, Query

from ..database import connection

router = APIRouter(prefix="/catalog", tags=["catalog"])


def get_product(product_id: int) -> dict:
    with connection("catalog") as database:
        product = database.execute("SELECT * FROM products WHERE id = ?", (product_id,)).fetchone()
    if product is None:
        raise HTTPException(status_code=404, detail="Product not found")
    return dict(product)


@router.get("/products")
def list_products(
    category: str | None = None,
    search: str | None = Query(default=None, max_length=80),
) -> list[dict]:
    query = "SELECT * FROM products WHERE stock > 0"
    parameters: list[object] = []
    if category and category != "All":
        query += " AND category = ?"
        parameters.append(category)
    if search:
        query += " AND (name LIKE ? OR description LIKE ?)"
        term = f"%{search.strip()}%"
        parameters.extend((term, term))
    query += " ORDER BY id"
    with connection("catalog") as database:
        return [dict(product) for product in database.execute(query, parameters).fetchall()]


@router.get("/categories")
def list_categories() -> list[str]:
    with connection("catalog") as database:
        rows = database.execute("SELECT DISTINCT category FROM products ORDER BY category").fetchall()
    return [row["category"] for row in rows]
