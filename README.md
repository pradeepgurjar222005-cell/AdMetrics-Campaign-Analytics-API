# AdMetrics & Campaign Analytics REST API

A lightweight Ad Campaign Analytics REST API and Web Dashboard built with **Python (FastAPI)**, **SQLite (SQL)**, and **HTML/CSS/JavaScript**.

## Key Features
- **RESTful Campaign Management:** Create, list, filter, and delete ad campaigns with Pydantic validation.
- **SQL Analytics Engine:** Real-time calculation of **CTR (%)**, **CPC**, and **ROAS** using SQL aggregation.
- **Interactive Dashboard & Swagger UI:** Built-in web dashboard (`/`) and auto-generated OpenAPI docs (`/docs`).
- **Security Controls:** Parameterized SQL queries (SQLi prevention), `X-API-Key` header authentication for write routes, XSS-safe DOM rendering, and HTTP security headers (`X-Frame-Options`, `X-Content-Type-Options`).

## API Endpoints
| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/` | Interactive Web Dashboard |
| `GET` | `/docs` | Swagger OpenAPI Documentation |
| `GET` | `/api/campaigns` | List campaigns (supports `?status=active` or `paused`) |
| `POST` | `/api/campaigns` | Create a new campaign (requires `X-API-Key`) |
| `DELETE` | `/api/campaigns/{id}` | Delete a campaign (requires `X-API-Key`) |
| `GET` | `/api/analytics/summary` | Overall KPIs (Spend, Revenue, CTR, CPC, ROAS) |

## Run Locally
```bash
pip install -r requirements.txt
uvicorn app:app --reload
```
Open `http://127.0.0.1:8000` for the dashboard or `http://127.0.0.1:8000/docs` for Swagger API docs.
