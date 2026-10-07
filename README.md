# XRecon | High-Performance Parquet Indexer & ClickHouse Search Engine

XRecon is an enterprise-grade platform built with **Python (FastAPI)**, **ClickHouse (Analytical Search Engine)**, **PostgreSQL (System State & Metadata)**, and **Vue.js 3 + Bun**. It allows users to inspect large local Parquet files (tens of millions of rows) without HTTP uploads, choose target columns for indexing, stream data into optimized ClickHouse tables, and query them via ultra-fast Search APIs with Token UUID path routing and hourly/daily/weekly rate limits.

---

## Screenshots

| | |
|---|---|
| ![Login](docs/screenshots/login.png) **Secure Login** — obfuscated dashboard base path, forced password rotation | ![Datasets](docs/screenshots/dashboard-datasets.png) **Datasets & Parquet Indexer** — inspect, index and stream millions of rows without uploads |
| ![Telegram Bot](docs/screenshots/telegram-bot.png) **Telegram Bot Integration** — coin economy, field pricing & aliases, runtime telemetry, broadcast | ![Search Playground](docs/screenshots/search-playground.png) **Search Playground** — sub-10ms ClickHouse queries with contains / exact / prefix matching |
| ![API Tokens](docs/screenshots/api-tokens.png) **API Tokens & Quotas** — UUID path routing, hashed keys, hourly/daily/weekly quotas | ![System & Backup](docs/screenshots/system-backup.png) **System & Health** — live service status, database backup/restore, admin audit log |

---

## Key Features

1. **Local Parquet File Processing (No Uploads):**
   - Directly accesses local system files from disk, avoiding network overhead for multi-gigabyte datasets.
   - Automatically inspects file schema, row count, file size, ClickHouse type mappings, and sample preview data using PyArrow.
   - Generates suggested `dataset_id` (slug) and `display_name`.
   - Interactive column selection for building ClickHouse primary and secondary skip indexes (Bloom Filter / MinMax).

2. **Dual Database Architecture:**
   - **PostgreSQL (SQLAlchemy 2.0 Async):** Manages users, dataset metadata, API tokens, audit logs, and rate-limiting counters.
   - **ClickHouse (MergeTree Engine):** Powers sub-10ms analytical and substring searches across tens of millions of records.

3. **Dynamic Dashboard Base Path & Forced Password Change:**
   - Supports auto-generated secure random base paths (e.g., `/dash_b8db5bb4`) or custom paths configured in `.env`.
   - Initial administrator credentials configured via `.env`.
   - **Mandatory Password Change:** When signing in with initial credentials, the platform detects `must_change_password: true` and blocks all dashboard views until the password is changed.

4. **API Token Management & Tiered Rate Limiting:**
   - Each token receives a unique **Token UUID** embedded directly in the API path:
     ```http
     GET /api/v1/{token_uuid}/search?dataset_id=...&q=...
     ```
   - Cryptographically secure API keys (`X-API-Key`).
   - Granular quota controls:
     - **Hourly limit (Requests per hour)**
     - **Daily limit (Requests per day)**
     - **Weekly limit (Requests per week)**
   - Returns standard `429 Too Many Requests` responses with `X-RateLimit-*` headers upon quota exhaustion.

5. **Search Playground (Dashboard):**
   - Live query console supporting `contains` (substring), `exact` (=), and `prefix` (starts-with) match types.
   - Displays real-time ClickHouse latency in milliseconds (`took_ms`), pagination, JSON export, and sample cURL generators.

6. **Modern Toolchain:**
   - Python dependencies managed by **uv**.
   - Frontend built and packaged using **Bun**.
   - Fully containerized via **Docker Compose** with environment-driven volumes and port bindings.

7. **OxaPay Payment Gateway (Coin Purchases):**
   - Admin-configurable coin packages (name, coins, price) sold inside the Telegram bot via hosted OxaPay payment links.
   - Advanced tabbed Payments dashboard: revenue & order analytics (SVG charts, status distribution, package performance), a full transaction ledger (filter, search, cancel open orders, re-sync status from OxaPay), and package CRUD.
   - HMAC-SHA512-verified payment webhooks (`/api/v1/payments/webhook`) with exactly-once coin crediting, plus an OxaPay status re-sync fallback and user-side payment history in the bot.

---

## Quick Start with Docker Compose

### 1. Configure Environment Variables
Copy the template configuration file:

```bash
cp .env.example .env
```

Review or customize values in `.env`:

```env
# Dashboard Base Path (leave empty to auto-generate a random secure path)
DASHBOARD_BASE_PATH=

# Initial Admin Credentials (forced change on first sign-in)
INITIAL_ADMIN_USERNAME=admin
INITIAL_ADMIN_PASSWORD=admin123456

# Local Parquet directory mount
PARQUETS_LOCAL_DIR=./parquets

# Database storage volumes (stored in persistent system location)
POSTGRES_DATA_DIR=/var/lib/xrecon/postgres
CLICKHOUSE_DATA_DIR=/var/lib/xrecon/clickhouse
CLICKHOUSE_LOG_DIR=/var/lib/xrecon/clickhouse-logs
```

### 2. Start the Stack
```bash
docker compose up -d --build
```

The services will initialize with automatic health checks:
- **Web Dashboard:** `http://localhost:5173` (or redirected via `http://localhost:8000`)
- **Interactive Swagger Docs:** `http://localhost:8000/api/v1/docs`

---

## Local Development (Without Docker)

### Backend (FastAPI + uv)
```bash
cd backend
uv venv .venv --python 3.12
uv pip install -e .
uv run python run.py
```

### Frontend (Vue.js + Bun)
```bash
cd frontend
bun install
bun run dev
```

---

## Search API Reference

Clients must obtain an API Token from the dashboard before querying the search endpoints.

### 1. Search via GET (Query Parameters)
```bash
curl -X GET "http://localhost:8000/api/v1/3986e5b3-8de1-459a-a46e-1dc376e3c608/search?dataset_id=bank_mellat&q=09121234567&field=phone_number&match_type=contains&page=1&page_size=25" \
     -H "X-API-Key: xrk_live_your_secret_key"
```

### 2. Search via POST (JSON Body)
```bash
curl -X POST "http://localhost:8000/api/v1/3986e5b3-8de1-459a-a46e-1dc376e3c608/search" \
     -H "X-API-Key: xrk_live_your_secret_key" \
     -H "Content-Type: application/json" \
     -d '{
       "dataset_id": "bank_mellat",
       "query": "09121234567",
       "field": "phone_number",
       "match_type": "contains",
       "page": 1,
       "page_size": 25
     }'
```

### Response Example:
```json
{
  "dataset_id": "bank_mellat",
  "display_name": "Bank Mellat",
  "total": 1,
  "page": 1,
  "page_size": 25,
  "total_pages": 1,
  "took_ms": 3.8,
  "indexed_columns": ["national_code", "card_number", "phone_number"],
  "columns": ["national_code", "bank_account", "card_number", "full_name", "phone_number"],
  "results": [
    {
      "national_code": "0012345678",
      "bank_account": "1487869970",
      "card_number": "6104337372881621",
      "full_name": "John Doe",
      "phone_number": "09121234567"
    }
  ]
}
```

### Rate Limiting Headers:
- `X-RateLimit-Limit-Hour`: Allowed requests in the current hour window.
- `X-RateLimit-Remaining-Hour`: Remaining requests before exhaustion.
- `X-RateLimit-Limit-Day`: Allowed requests in the 24-hour window.
- `X-RateLimit-Remaining-Day`: Remaining requests in the 24-hour window.
- `X-RateLimit-Limit-Week`: Allowed requests in the 7-day window.
- `X-RateLimit-Remaining-Week`: Remaining requests in the 7-day window.

If any limit is reached, an HTTP `429 Too Many Requests` error is returned.

---

## Project Structure

```
xrecon/
├── backend/
│   ├── app/
│   │   ├── api/             # API routes (Auth, Datasets, Tokens, Search, System)
│   │   ├── db/              # SQLAlchemy models, ClickHouse client, and async sessions
│   │   ├── schemas/         # Pydantic v2 schemas and validation
│   │   ├── services/        # Parquet inspector, ClickHouse ingestion, Token and Rate Limiter
│   │   ├── config.py        # Settings loaded from .env
│   │   └── main.py          # FastAPI application entrypoint and lifespan management
│   ├── Dockerfile           # Backend container build via uv
│   └── pyproject.toml       # Python package dependencies and build configuration
├── frontend/
│   ├── src/
│   │   ├── api/             # Axios API client with auth interceptors
│   │   ├── components/      # UI components (Navbar, Sidebar, Password Modal)
│   │   ├── layouts/         # Dashboard layout
│   │   ├── router/          # Vue Router with navigation guards
│   │   ├── stores/          # Pinia stores (Auth, Datasets, Tokens)
│   │   └── views/           # Views (Login, Datasets, Tokens, Search, System)
│   ├── Dockerfile           # Frontend container build via Bun
│   └── package.json         # Frontend dependencies and scripts
├── parquets/                # Sample local Parquet datasets
├── tests/                   # End-to-end automated integration tests
├── docker-compose.yml       # Container orchestration (Postgres, ClickHouse, Backend, Frontend)
├── .env.example             # Complete environment configuration template
└── README.md
```
