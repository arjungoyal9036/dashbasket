from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .database import initialize_databases
from . import settings
from .services import cart, catalog, chat, notifications, orders


@asynccontextmanager
async def lifespan(_: FastAPI):
    initialize_databases()
    yield


app = FastAPI(
    title="DashBasket API",
    description="Quick-commerce API gateway for catalog, cart, orders, payments, and notifications.",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["GET", "POST", "PATCH", "DELETE"],
    allow_headers=["Content-Type"],
)

app.include_router(catalog.router, prefix="/api/v1")
app.include_router(cart.router, prefix="/api/v1")
app.include_router(chat.router, prefix="/api/v1")
app.include_router(orders.router, prefix="/api/v1")
app.include_router(notifications.router, prefix="/api/v1")


@app.get("/api/v1/health", tags=["ops"])
def health():
    return {"service": "dashbasket-api-gateway", "status": "ok"}
