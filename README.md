# Fashion Scraper

A production-ready web scraper that crawls GAP fashion pages, extracts product data and images, classifies clothing type using OpenAI CLIP, deduplicates images via perceptual hashing, and stores everything in PostgreSQL + AWS S3. A FastAPI REST API exposes the data to downstream services.

---

## Table of Contents

- [Architecture](#architecture)
- [Prerequisites](#prerequisites)
- [Project Structure](#project-structure)
- [Local Setup](#local-setup)
- [Environment Variables](#environment-variables)
- [Running the API](#running-the-api)
- [Running the Scraper](#running-the-scraper)
- [API Reference](#api-reference)
- [Running Tests](#running-tests)
- [Docker (Full Stack)](#docker-full-stack)
- [AWS Deployment Notes](#aws-deployment-notes)
- [Troubleshooting](#troubleshooting)
- [Legal & Ethical Use](#legal--ethical-use)

---

## Architecture

```
┌─────────────────────────────────────────────────────────┐
│                      FastAPI (port 8000)                 │
│   GET /products   GET /health   POST /scrape/trigger     │
└────────────────────────┬────────────────────────────────┘
                         │
          ┌──────────────▼──────────────┐
          │        Scraper Pipeline      │
          │  crawler.py (Playwright)     │
          │  parser.py  (BeautifulSoup)  │
          │  scheduler.py (APScheduler)  │
          └──────────────┬──────────────┘
                         │
          ┌──────────────▼──────────────┐
          │      Classifier Pipeline     │
          │  clip_tagger.py  (CLIP)      │
          │  deduplicator.py (imagehash) │
          └──────────────┬──────────────┘
                         │
          ┌──────────────▼──────────────┐
          │          Storage             │
          │  PostgreSQL (products +      │
          │  product_images tables)      │
          │  AWS S3 / local /data/images │
          └─────────────────────────────┘
```

**Scrape flow:**
1. Playwright opens a headless Chromium browser and navigates GAP category pages
2. Scrolls to load all products, collects product page links
3. Visits each product page and extracts name, price, colors, sizes, image URLs
4. Downloads each image, computes a perceptual hash to skip duplicates
5. Runs each image through CLIP to classify it (shirt / pants / dress / etc.)
6. Saves product to PostgreSQL (upsert on `product_url`) and image to S3 or local disk
7. Runs automatically every day at 02:00 via APScheduler

---

## Prerequisites

| Tool | Version | Install |
|------|---------|---------|
| Python | 3.11+ | [python.org](https://www.python.org/downloads/) |
| Docker Desktop | latest | [docker.com](https://www.docker.com/products/docker-desktop/) |
| Git | any | [git-scm.com](https://git-scm.com/) |

> AWS credentials are only needed if you want S3 image storage. Dev mode uses local disk by default.

---

## Project Structure

```
fashion-scraper/
├── scraper/
│   ├── crawler.py          # Playwright crawler — navigates GAP product pages
│   ├── parser.py           # Extracts name, price, color, sizes, image URLs from HTML
│   └── scheduler.py        # APScheduler cron job — runs crawl every 24h
├── classifier/
│   ├── clip_tagger.py      # CLIP model — classifies image into category label
│   └── deduplicator.py     # Perceptual hash check before storing
├── storage/
│   ├── models.py           # SQLAlchemy ORM models (Product, ProductImage)
│   ├── db.py               # Async DB engine + session factory
│   ├── s3_uploader.py      # Upload image bytes to S3 or local disk
│   └── crud.py             # DB insert/query helpers
├── api/
│   ├── main.py             # FastAPI app entry point
│   ├── routes/
│   │   ├── products.py     # Product endpoints
│   │   ├── scrape.py       # Manual scrape trigger
│   │   └── health.py       # Health check
│   └── schemas.py          # Pydantic request/response models
├── migrations/
│   ├── env.py              # Alembic async env config
│   └── versions/
│       └── 0001_initial.py # Initial schema migration
├── tests/
│   ├── test_crawler.py
│   ├── test_classifier.py
│   └── test_api.py
├── data/images/            # Local image storage (dev mode)
├── .env.example
├── Dockerfile
├── docker-compose.yml
└── requirements.txt
```

---

## Local Setup

### 1. Clone the repo

```bash
git clone <repo-url>
cd fashion-scraper
```

### 2. Create a virtual environment (recommended)

```bash
python3.11 -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
pip install git+https://github.com/openai/CLIP.git   # CLIP is not on PyPI
playwright install chromium
```

### 4. Configure environment

```bash
cp .env.example .env
```

Edit `.env` — the defaults work for local dev with `USE_LOCAL_STORAGE=true`. You only need to change `DATABASE_URL` if you're not using the Docker DB.

### 5. Start PostgreSQL via Docker

```bash
docker compose up db -d
```

### 6. Run database migrations

```bash
alembic upgrade head
```

### 7. Start the API

```bash
uvicorn api.main:app --host 0.0.0.0 --port 8000 --reload
```

Verify it's running:

```bash
curl http://localhost:8000/health
# {"status":"ok","db":"ok"}
```

---

## Environment Variables

Copy `.env.example` to `.env` and fill in values:

| Variable | Default | Description |
|----------|---------|-------------|
| `DATABASE_URL` | `postgresql+asyncpg://user:password@localhost:5432/fashion_scraper` | Async PostgreSQL connection string |
| `USE_LOCAL_STORAGE` | `true` | `true` = save images to `./data/images/`, `false` = upload to S3 |
| `AWS_ACCESS_KEY_ID` | — | Required only if `USE_LOCAL_STORAGE=false` |
| `AWS_SECRET_ACCESS_KEY` | — | Required only if `USE_LOCAL_STORAGE=false` |
| `AWS_BUCKET_NAME` | `fashion-scraper-images` | S3 bucket name |
| `AWS_REGION` | `us-east-1` | AWS region |
| `SCRAPE_DELAY_MIN` | `1.0` | Min seconds between requests |
| `SCRAPE_DELAY_MAX` | `3.0` | Max seconds between requests |
| `MAX_PRODUCTS_PER_RUN` | `200` | Max products scraped per run |
| `API_HOST` | `0.0.0.0` | Uvicorn bind host |
| `API_PORT` | `8000` | Uvicorn bind port |

---

## Running the API

```bash
uvicorn api.main:app --host 0.0.0.0 --port 8000 --reload
```

Interactive API docs available at: `http://localhost:8000/docs`

---

## Running the Scraper

**Trigger manually via API:**

```bash
curl -X POST http://localhost:8000/scrape/trigger
# {"message":"Scrape job started in background"}
```

**Run the scheduler directly** (runs once immediately, then daily at 02:00):

```bash
python -m scraper.scheduler
```

The scraper targets these GAP categories:

| Slug | URL |
|------|-----|
| `mens-shirts` | gap.com/browse/category.do?cid=1096682 |
| `mens-pants` | gap.com/browse/category.do?cid=1049556 |
| `mens-shorts` | gap.com/browse/category.do?cid=1049558 |
| `womens-tops` | gap.com/browse/category.do?cid=1049524 |
| `womens-pants` | gap.com/browse/category.do?cid=1049530 |
| `womens-dresses` | gap.com/browse/category.do?cid=1049534 |

---

## API Reference

### `GET /health`
Returns API and DB status.

```bash
curl http://localhost:8000/health
```
```json
{"status": "ok", "db": "ok"}
```

### `GET /products`
Paginated list of all products.

```bash
curl "http://localhost:8000/products?limit=10&offset=0"
```

### `GET /products/{id}`
Single product with all images.

```bash
curl http://localhost:8000/products/3f1b2c4d-...
```

### `GET /products/search?q=`
Text search on product name and category.

```bash
curl "http://localhost:8000/products/search?q=jacket"
```

### `GET /products/category/{category}`
Filter by category label.

```bash
curl "http://localhost:8000/products/category/shirt?limit=20"
```

Available categories: `shirt`, `pants`, `shorts`, `dress`, `jacket`, `skirt`, `sweater`, `jeans`, `coat`, `suit`, `unknown`

### `POST /scrape/trigger`
Trigger a full scrape job in the background.

```bash
curl -X POST http://localhost:8000/scrape/trigger
```

---

## Running Tests

```bash
pytest tests/ -v
```

Tests use mocks for CLIP, the database, and the HTTP client — no live services needed.

---

## Docker (Full Stack)

Runs the DB, API, and scraper scheduler together:

```bash
# Build and start all services
docker compose up --build

# Start only the DB (then run API locally)
docker compose up db -d

# Stop everything
docker compose down

# Stop and delete DB volume (full reset)
docker compose down -v
```

Services:

| Service | Port | Description |
|---------|------|-------------|
| `db` | 5432 | PostgreSQL 15 |
| `api` | 8000 | FastAPI app |
| `scraper` | — | APScheduler daemon |

---

## AWS Deployment Notes

For production on AWS:

1. **Database** — Use Amazon RDS (PostgreSQL 15). Set `DATABASE_URL` to your RDS endpoint.
2. **Image Storage** — Set `USE_LOCAL_STORAGE=false` and provide S3 credentials. Create an S3 bucket with public read or use CloudFront.
3. **Container Registry** — Push the Docker image to Amazon ECR:
   ```bash
   aws ecr create-repository --repository-name fashion-scraper
   docker tag fashion-scraper:latest <account>.dkr.ecr.<region>.amazonaws.com/fashion-scraper:latest
   docker push <account>.dkr.ecr.<region>.amazonaws.com/fashion-scraper:latest
   ```
4. **Compute** — Deploy on ECS Fargate (two task definitions: `api` and `scraper`) or a single EC2 instance.
5. **Secrets** — Store `.env` values in AWS Secrets Manager or SSM Parameter Store and inject at runtime.
6. **Load Balancer** — Put an ALB in front of the API task for HTTPS termination.

---

## Troubleshooting

| Error | Fix |
|-------|-----|
| `docker: command not found` | Use `docker compose` (with a space), not `docker-compose` |
| `Cannot connect to Docker daemon` | Open Docker Desktop and wait for it to fully start |
| `ModuleNotFoundError: No module named 'clip'` | Run `pip install git+https://github.com/openai/CLIP.git` |
| `ModuleNotFoundError: No module named 'playwright'` | Run `pip install playwright && playwright install chromium` |
| `alembic: cannot import name 'Timestamp'` | Upgrade SQLAlchemy: `pip install "sqlalchemy[asyncio]>=2.0"` |
| `Connection refused on port 5432` | Run `docker compose up db -d` first |
| Scraper timeout on GAP pages | GAP may be rate-limiting — increase `SCRAPE_DELAY_MIN/MAX` in `.env` |

---

## Legal & Ethical Use

This project is for **personal and educational use only**.

- Respects `robots.txt` by default
- Adds random 1–3 second delays between requests
- Does not bypass authentication or paywalls
- Do not use for large-scale commercial data collection without explicit permission from the retailer
