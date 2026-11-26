# FastAPI Double-Entry Ledger Service

A **Python (FastAPI)** fintech microservice demonstrating **double-entry bookkeeping** with `Decimal` precision, `Idempotency-Key` deduplication, overdraft protection, Docker Compose (PostgreSQL + Redis), and automated unit tests.

## Quick Start

```bash
pip install -r requirements.txt
python3 -m unittest discover -s tests -v
uvicorn app.main:app --reload
```
