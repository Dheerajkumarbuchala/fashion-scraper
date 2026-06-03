# fashion-scraper

A production-ready web scraper that crawls GAP fashion pages, extracts product data and images, classifies clothing type using CLIP, deduplicates images via perceptual hashing, and stores everything in PostgreSQL + AWS S3. A FastAPI REST API exposes the data to downstream services.

---

## Prerequisites
- Python 3.11+
- Docker & docker-compose
- PostgreSQL 15 (or use the Docker service)

---

## Setup

```bash
# 1. Clone and enter the project
git clone <repo-url>
cd fashion-scraper

# 2. Install dependencies
pip install -r requirements.txt
playwright install chromium

# 3. Configure environment
cp .env.example .env
# Edit .env — set DATABASE_URL and AWS credentials (or keep USE_LOCAL_STORAGE=true for dev)

# 4. Start the database
docker-compose up db -d

# 5. Run migrations
alembic upgrade head

# 6. Start the API
uvicorn api.main:app --host 0.0.0.0 --port 8000 --reload
```

To run the full stack (API + DB + scheduler):
```bash
docker-compose up --build
```

---

## Triggering a Manual Scrape

```bash
curl -X POST http://localhost:8000/scrape/trigger
```

The scraper also runs automatically every day at 02:00 via APScheduler.

---

## API Usage

```bash
# Health check
curl http://localhost:8000/health

# List products (paginated)
curl "http://localhost:8000/products?limit=10&offset=0"

# Get a single product
curl http://localhost:8000/products/<uuid>

# Search by name or category
curl "http://localhost:8000/products/search?q=jacket"

# Filter by category
curl http://localhost:8000/products/category/shirt
```

---

## Running Tests

```bash
pytest tests/ -v
```

---

## AWS Deployment Notes
- Set `USE_LOCAL_STORAGE=false` and provide AWS credentials in `.env` to store images in S3.
- For ECS/EKS deployment, push the Docker image to ECR and point `DATABASE_URL` to an RDS instance.
- Use AWS Secrets Manager or Parameter Store to inject `.env` values at runtime.

---

## Legal / Ethical Use

This tool is for **personal and demo use only**. It respects `robots.txt` by default and adds random delays (1–3 s) between requests. Do not use this for large-scale commercial data collection without permission from the retailer.
