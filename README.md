# Inventory Orders API

This API facilitates the management of inventory and orders of an online store. It provides endpoints to admins for inventory management, allows Public user to register as customers to buy and manage their past orders.

See [Requirements](docs/requirements.md) for business rules, permissions, and acceptance criteria.

## Prerequisites
- Python 3.14.6
- Git

## Local Setup

1. Create and activate a virtual environment:
   ```bash
   python -m venv .venv
   # Git Bash:
   source .venv/Scripts/activate
   # PowerShell:
   .\.venv\Scripts\Activate.ps1
   ```
2. Install development dependencies:
   ```bash
   python -m pip install -r requirements-dev.txt
   ```
3. Copy environment variables template:
   ```bash
   cp .env.example .env
   ```

## Running Locally

```bash
python -m uvicorn app.main:app --reload
```

Verify the server is alive:
- Liveness check: `GET /api/v1/health/live`
- API docs: `GET /api/v1/scalar`

## Quality Checks & Tests

```bash
python -m ruff check .
python -m ruff format --check .
python -m pytest -v
```

## Planned Deployment Gate
-  This backend runs on a ₹0 budget, using free hosting environments like Neon or Supabase, with a Docker fallback when no suitable free alternative is available.