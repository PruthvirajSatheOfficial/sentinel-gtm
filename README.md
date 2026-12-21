# SentinelGTM
[![SentinelGTM CI](https://github.com/PruthvirajSatheOfficial/sentinel-gtm/actions/workflows/ci.yml/badge.svg)](https://github.com/PruthvirajSatheOfficial/sentinel-gtm/actions/workflows/ci.yml)

A FastAPI backend for go-to-market teams. It collects buying signals about company accounts, scores them, flags hot leads, and uses Google Gemini to suggest buying intents and write outreach briefs.

## Features

- Account create, read, update and delete, keyed by domain
- Signal ingestion: single event, batch (up to 500), CSV (up to 1 MB) and HMAC-signed webhook
- Signal deduplication by `external_id`
- Scoring from 0 to 100 with a 14-day half-life
- Hot-lead alerts to an outbound webhook
- AI buying intents (fuzzy-deduplicated) and outreach briefs

**Stack:** Python 3.12, FastAPI, SQLAlchemy, PostgreSQL 16, Alembic, Gemini, RapidFuzz, pytest

## Configuration

Create a `.env` file in the project root:

| Variable | Default | Purpose |
|---|---|---|
| `DATABASE_URL` | `postgresql://postgres:postgres@localhost:5432/sentinel_gtm` | Database (Compose overrides it) |
| `GEMINI_API_KEY` | empty | Needed for intents and briefs |
| `GEMINI_MODEL` | `gemini-3.8-flash` | Gemini model |
| `INGESTION_API_KEY` | empty | Value clients send as `X-API-Key`; protected routes reject everything if unset |
| `INBOUND_WEBHOOK_SECRET` | empty | Verifies inbound webhooks |
| `WEBHOOK_URL` | empty | Where hot-lead alerts go |
| `WEBHOOK_SECRET` | empty | Signs outbound alerts |
| `HOT_LEAD_THRESHOLD` | `0.75` | Score fraction that counts as hot |
| `DEDUPLICATION_THRESHOLD` | `0.9` | Similarity that counts as a duplicate intent |

## Run with Docker

```bash
docker compose up --build
```
Docker Compose starts PostgreSQL, applies pending database migrations using Alembic, and starts the FastAPI application only after the migrations complete successfully.

API docs: http://localhost:8000/docs

## Run locally

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt -r requirements-dev.txt
docker compose up -d db
alembic upgrade head
uvicorn app.main:app --reload
```
## Database Migrations

Database schema changes are managed exclusively through Alembic.

Apply pending migrations:

```bash
alembic upgrade head
```

Check the current database revision:

```bash
alembic current
```

Generate a migration after changing SQLAlchemy models:

```bash
alembic revision --autogenerate -m "description"
```

Review generated migrations before applying them.


## Example

```bash
curl -X POST http://localhost:8000/ingest/event \
  -H "X-API-Key: $INGESTION_API_KEY" -H "Content-Type: application/json" \
  -d '{"domain":"acme.com","signal_type":"demo_request","external_id":"evt-1"}'
```

## Endpoints

| Method | Path | API key |
|---|---|---|
| GET | `/` | No |
| GET | `/accounts/`, `/accounts/{id}` | No |
| POST / PUT / DELETE | `/accounts/create`, `/accounts/{id}` | Yes |
| POST | `/ingest/event`, `/ingest/batch`, `/ingest/csv` | Yes |
| POST | `/ingest/webhook/{source}` | `X-Signature-SHA256` HMAC |
| GET | `/insights/hot-leads`, `/insights/accounts/{id}` | No |
| GET | `/buying_intents/{id}`, `/outreach-briefs/{id}` | No |
| POST | `/buying_intents/{id}` | Yes |
| POST | `/outreach-briefs/{id}` | Yes |

**Signal types and weights:** `website_visit` 5, `content_download` 10, `job_posting` 15, `pricing_view` 20, `funding_round` 25, `demo_request` 40.

## Tests

```bash
pytest
```

Tests use in-memory SQLite and a fake Gemini client.