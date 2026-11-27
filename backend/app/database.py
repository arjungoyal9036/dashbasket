import os
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator


PRODUCTS = [
    {"id": 1, "name": "Alphonso Mangoes", "description": "Sweet, juicy and sunshine-ripe", "category": "Fruits", "price": 149, "mrp": 199, "unit": "2 pcs", "emoji": "🥭", "color": "mango", "stock": 20, "rating": 4.8, "tag": "Bestseller"},
    {"id": 2, "name": "Avocado", "description": "Creamy Hass avocado, perfectly ripe", "category": "Fruits", "price": 89, "mrp": 119, "unit": "1 pc", "emoji": "🥑", "color": "avocado", "stock": 18, "rating": 4.6, "tag": "Fresh pick"},
    {"id": 3, "name": "Farm Fresh Milk", "description": "Full cream milk from local farms", "category": "Dairy", "price": 34, "mrp": 36, "unit": "500 ml", "emoji": "🥛", "color": "milk", "stock": 40, "rating": 4.9, "tag": "Daily essential"},
    {"id": 4, "name": "Sourdough Bread", "description": "Slow-fermented, baked this morning", "category": "Bakery", "price": 89, "mrp": 110, "unit": "1 loaf", "emoji": "🍞", "color": "bread", "stock": 12, "rating": 4.7, "tag": "Just baked"},
    {"id": 5, "name": "Blueberries", "description": "Plump, sweet antioxidant-rich berries", "category": "Fruits", "price": 129, "mrp": 159, "unit": "125 g", "emoji": "🫐", "color": "berries", "stock": 15, "rating": 4.8, "tag": "Farm fresh"},
    {"id": 6, "name": "Organic Spinach", "description": "Tender green leaves, washed and ready", "category": "Vegetables", "price": 39, "mrp": 49, "unit": "200 g", "emoji": "🥬", "color": "spinach", "stock": 25, "rating": 4.5, "tag": "Organic"},
    {"id": 7, "name": "Free Range Eggs", "description": "Protein-rich eggs from happy hens", "category": "Dairy", "price": 99, "mrp": 119, "unit": "6 pcs", "emoji": "🥚", "color": "eggs", "stock": 22, "rating": 4.9, "tag": "Farm fresh"},
    {"id": 8, "name": "Chocolate Cookies", "description": "Crispy edges, gooey chocolate chips", "category": "Snacks", "price": 79, "mrp": 99, "unit": "150 g", "emoji": "🍪", "color": "cookies", "stock": 16, "rating": 4.7, "tag": "Treat yourself"},
]


def data_directory() -> Path:
    directory = Path(os.environ.get("DASHBASKET_DATA_DIR", Path(__file__).resolve().parents[2] / "data"))
    directory.mkdir(parents=True, exist_ok=True)
    return directory


@contextmanager
def connection(service: str) -> Iterator[sqlite3.Connection]:
    database = sqlite3.connect(data_directory() / f"{service}.db")
    database.row_factory = sqlite3.Row
    try:
        yield database
        database.commit()
    except Exception:
        database.rollback()
        raise
    finally:
        database.close()


def initialize_databases() -> None:
    with connection("catalog") as database:
        database.execute(
            """CREATE TABLE IF NOT EXISTS products (
                id INTEGER PRIMARY KEY, name TEXT NOT NULL, description TEXT NOT NULL,
                category TEXT NOT NULL, price INTEGER NOT NULL, mrp INTEGER NOT NULL,
                unit TEXT NOT NULL, emoji TEXT NOT NULL, color TEXT NOT NULL,
                stock INTEGER NOT NULL, rating REAL NOT NULL, tag TEXT NOT NULL
            )"""
        )
        database.executemany(
            """INSERT OR IGNORE INTO products
               (id, name, description, category, price, mrp, unit, emoji, color, stock, rating, tag)
               VALUES (:id, :name, :description, :category, :price, :mrp, :unit,
                       :emoji, :color, :stock, :rating, :tag)""",
            PRODUCTS,
        )

    with connection("cart") as database:
        database.execute(
            """CREATE TABLE IF NOT EXISTS cart_items (
                cart_id TEXT NOT NULL, product_id INTEGER NOT NULL, quantity INTEGER NOT NULL,
                PRIMARY KEY (cart_id, product_id)
            )"""
        )

    with connection("orders") as database:
        database.execute(
            """CREATE TABLE IF NOT EXISTS orders (
                id TEXT PRIMARY KEY, cart_id TEXT NOT NULL, status TEXT NOT NULL,
                subtotal INTEGER NOT NULL, delivery_fee INTEGER NOT NULL, total INTEGER NOT NULL,
                address TEXT NOT NULL, items TEXT NOT NULL, created_at TEXT NOT NULL
            )"""
        )

    with connection("payments") as database:
        database.execute(
            """CREATE TABLE IF NOT EXISTS payments (
                id TEXT PRIMARY KEY, order_id TEXT NOT NULL, amount INTEGER NOT NULL,
                method TEXT NOT NULL, status TEXT NOT NULL, created_at TEXT NOT NULL
            )"""
        )

    with connection("notifications") as database:
        database.execute(
            """CREATE TABLE IF NOT EXISTS notifications (
                id INTEGER PRIMARY KEY AUTOINCREMENT, order_id TEXT NOT NULL,
                message TEXT NOT NULL, created_at TEXT NOT NULL
            )"""
        )
