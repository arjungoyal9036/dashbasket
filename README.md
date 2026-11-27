# DashBasket

DashBasket is a quick-commerce demo for everyday groceries, inspired by the
10-minute delivery experience. It has a React storefront and a FastAPI backend
organized around catalog, cart, order, payment, and notification service
boundaries.

## Run locally

Requires Python 3.10+ and Node.js 20+.

### Start the FastAPI API

```powershell
cd Day16\dashbasket
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r backend\requirements.txt
python -m uvicorn backend.app.main:app --reload
```

The API is available at http://127.0.0.1:8000 and interactive docs at
http://127.0.0.1:8000/docs. The first run creates a `data` directory with a
separate SQLite database for each service.

### Configure the chatbot and image generation

The project root contains a local `.env` file, which is excluded from Git. The
chatbot uses Gemini when `GEMINI_API_KEY` is set and falls back to OpenAI if
Gemini is unavailable. The image-generation script uses the OpenAI Images API.
Keep keys in `.env`, never in chat, frontend code, or committed files. Restart
FastAPI after editing `.env`.

```dotenv
GEMINI_API_KEY=your-gemini-api-key
GEMINI_CHAT_MODEL=gemini-3.5-flash
OPENAI_API_KEY=your-new-api-key
OPENAI_CHAT_MODEL=gpt-4.1-mini
OPENAI_IMAGE_MODEL=gpt-image-2.6-flare
```

For Gemini chat only, the `OPENAI_API_KEY` can be left blank; OpenAI is only
needed for chat fallback and image generation.

In the project-root terminal with the Python virtual environment active, create
the product photography:

```powershell
python scripts\generate_store_images.py
```

It generates a hero image plus one product image for every catalog item under
`frontend\public\images`. Refresh the website after it completes. Existing SVG
artwork is kept as a fallback. To generate only certain images, for example:

```powershell
python scripts\generate_store_images.py --only hero-groceries avocado
```

Image API usage may incur charges. The storefront chatbot uses the configured
chat model through FastAPI; the API key is never sent to the browser. The
assistant can answer catalog questions but cannot place orders or handle
payments. A valid API key is required for both features.

### Start the React storefront

In another terminal:

```powershell
cd Day16\dashbasket\frontend
npm install
npm run dev
```

Open the URL Vite prints (usually http://localhost:5173). Vite proxies `/api`
requests to the FastAPI server.

## Storefront artwork

The hero, product cards, and basket use original local SVG grocery illustrations
in `frontend\public\images`. They are included with the project and require no
image API key or external image-generation service.

## Run with Docker Compose

Requires Docker Engine and the Docker Compose plugin. Copy `.env.example` to
`.env` and add your Gemini key if you want chatbot responses:

```powershell
Copy-Item .env.example .env
```

```dotenv
GEMINI_API_KEY=your-gemini-api-key
GEMINI_CHAT_MODEL=gemini-3.5-flash
DASHBASKET_PORT=8080
```

Build and start the frontend and API:

```powershell
docker compose up --build -d
docker compose ps
```

Open http://localhost:8080. The frontend is served by Nginx, which proxies API
requests to FastAPI; the API container is not exposed directly to the host.
SQLite databases are stored in the `dashbasket-data` Docker volume and survive
container rebuilds and restarts.

To inspect logs or stop the services:

```powershell
docker compose logs -f
docker compose down
```

`docker compose down` keeps the database volume. To permanently delete the
stored demo data as well, run `docker compose down --volumes`.

### Deploy the Compose app on an Azure VM

Create an Ubuntu VM, allow inbound TCP port 80 in its Network Security Group,
and install Docker Engine with the Compose plugin. Then connect over SSH and
run:

```bash
git clone https://github.com/arjungoyal9036/dashbasket.git
cd dashbasket
cp .env.example .env
nano .env
```

Set `DASHBASKET_PORT=80` and your `GEMINI_API_KEY` in `.env`, then start the
stack:

```bash
sudo docker compose up --build -d
sudo docker compose ps
sudo docker compose logs -f
```

Open `http://YOUR_VM_PUBLIC_IP`. Keep `.env` private. The SQLite volume
persists across container replacements; back it up before replacing the VM.
For HTTPS, point a domain to the VM and put a TLS reverse proxy such as Caddy
or Nginx in front of the Compose frontend.

## Service boundaries

| Service | API prefix | Own database | Responsibility |
|---|---|---|---|
| Catalog | `/api/v1/catalog` | `catalog.db` | Product listings, categories, and search |
| Cart | `/api/v1/cart` | `cart.db` | Guest carts and quantity changes |
| Orders | `/api/v1/orders` | `orders.db` | Checkout and order lifecycle |
| Payments | Internal service boundary | `payments.db` | Simulated payment authorization |
| Notifications | `/api/v1/notifications` | `notifications.db` | Order-placed notification events |

The local demo exposes one FastAPI API gateway so it can be started with one
command. The domain services and their databases remain separated; notifications
are recorded as a background task after checkout to demonstrate eventual
consistency. Payments are simulated and no real payment details are collected.
This is a learning project, not a production payment or identity system.

## Useful routes

- `GET /api/v1/health`
- `GET /api/v1/catalog/products?category=Fruits&search=banana`
- `POST /api/v1/chat`
- `GET /api/v1/cart/{cart_id}`
- `POST /api/v1/cart/{cart_id}/items`
- `POST /api/v1/orders`
- `GET /api/v1/orders/{order_id}`
- `GET /api/v1/notifications`

Run backend tests from the project root with `python -m pytest backend\tests`.
