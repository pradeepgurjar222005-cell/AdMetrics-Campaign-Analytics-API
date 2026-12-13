import os
import sqlite3
from typing import Optional
from fastapi import Depends, FastAPI, Header, HTTPException, Request
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

app = FastAPI(
    title="AdMetrics & Campaign Analytics API",
    description="REST API and Web Dashboard for Ad Campaign Analytics with SQL backend and security controls.",
    version="1.0.0",
)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_NAME = os.path.join(BASE_DIR, "campaigns.db")
API_KEY = os.getenv("ADMETRICS_API_KEY", "demo-secret-key-2027")


def get_db():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_db()
    try:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS campaigns (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                platform TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'active',
                impressions INTEGER NOT NULL,
                clicks INTEGER NOT NULL,
                conversions INTEGER NOT NULL,
                spend REAL NOT NULL,
                revenue REAL NOT NULL
            )
            """
        )
        count = conn.execute("SELECT COUNT(*) FROM campaigns").fetchone()[0]
        if count == 0:
            sample_data = [
                ("Search Brand Q1", "Google Search", "active", 120000, 5400, 420, 45000.0, 185000.0),
                ("YouTube App Install", "YouTube Ads", "active", 250000, 6200, 310, 62000.0, 172000.0),
                ("Display Retargeting", "Google Display", "paused", 95000, 1900, 115, 18500.0, 64000.0),
            ]
            conn.executemany(
                """
                INSERT INTO campaigns (name, platform, status, impressions, clicks, conversions, spend, revenue)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                sample_data,
            )
        conn.commit()
    finally:
        conn.close()


init_db()


@app.middleware("http")
async def add_security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "no-referrer"
    return response


def verify_api_key(x_api_key: Optional[str] = Header(default=None)):
    if x_api_key != API_KEY:
        raise HTTPException(status_code=401, detail="Invalid or missing X-API-Key header")


class CampaignCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=100)
    platform: str = Field(..., min_length=2, max_length=50)
    status: str = Field(default="active", pattern="^(active|paused)$")
    impressions: int = Field(..., ge=0)
    clicks: int = Field(..., ge=0)
    conversions: int = Field(..., ge=0)
    spend: float = Field(..., ge=0.0)
    revenue: float = Field(..., ge=0.0)


def enrich_metrics(row: sqlite3.Row) -> dict:
    data = dict(row)
    impressions = data["impressions"]
    clicks = data["clicks"]
    spend = data["spend"]
    revenue = data["revenue"]

    data["ctr_percent"] = round((clicks / impressions) * 100, 2) if impressions > 0 else 0.0
    data["cpc"] = round(spend / clicks, 2) if clicks > 0 else 0.0
    data["roas"] = round(revenue / spend, 2) if spend > 0 else 0.0
    return data


@app.get("/")
def serve_dashboard():
    return FileResponse(os.path.join(BASE_DIR, "static", "index.html"))


@app.get("/api/campaigns")
def list_campaigns(status: Optional[str] = None):
    conn = get_db()
    try:
        if status in ("active", "paused"):
            rows = conn.execute(
                "SELECT * FROM campaigns WHERE status = ? ORDER BY id DESC", (status,)
            ).fetchall()
        else:
            rows = conn.execute("SELECT * FROM campaigns ORDER BY id DESC").fetchall()
        return [enrich_metrics(row) for row in rows]
    finally:
        conn.close()


@app.post("/api/campaigns", status_code=201, dependencies=[Depends(verify_api_key)])
def create_campaign(campaign: CampaignCreate):
    conn = get_db()
    try:
        cursor = conn.execute(
            """
            INSERT INTO campaigns (name, platform, status, impressions, clicks, conversions, spend, revenue)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                campaign.name,
                campaign.platform,
                campaign.status,
                campaign.impressions,
                campaign.clicks,
                campaign.conversions,
                campaign.spend,
                campaign.revenue,
            ),
        )
        conn.commit()
        new_row = conn.execute(
            "SELECT * FROM campaigns WHERE id = ?", (cursor.lastrowid,)
        ).fetchone()
        return enrich_metrics(new_row)
    finally:
        conn.close()


@app.delete("/api/campaigns/{campaign_id}", dependencies=[Depends(verify_api_key)])
def delete_campaign(campaign_id: int):
    conn = get_db()
    try:
        cursor = conn.execute("DELETE FROM campaigns WHERE id = ?", (campaign_id,))
        conn.commit()
        if cursor.rowcount == 0:
            raise HTTPException(status_code=404, detail="Campaign not found")
        return {"message": f"Campaign {campaign_id} deleted successfully"}
    finally:
        conn.close()


@app.get("/api/analytics/summary")
def analytics_summary():
    conn = get_db()
    try:
        row = conn.execute(
            """
            SELECT
                COUNT(*) AS total_campaigns,
                COALESCE(SUM(impressions), 0) AS total_impressions,
                COALESCE(SUM(clicks), 0) AS total_clicks,
                COALESCE(SUM(conversions), 0) AS total_conversions,
                COALESCE(SUM(spend), 0) AS total_spend,
                COALESCE(SUM(revenue), 0) AS total_revenue
            FROM campaigns
            """
        ).fetchone()

        impressions = row["total_impressions"]
        clicks = row["total_clicks"]
        spend = row["total_spend"]
        revenue = row["total_revenue"]

        return {
            "total_campaigns": row["total_campaigns"],
            "total_impressions": impressions,
            "total_clicks": clicks,
            "total_conversions": row["total_conversions"],
            "total_spend": round(spend, 2),
            "total_revenue": round(revenue, 2),
            "overall_ctr_percent": round((clicks / impressions) * 100, 2) if impressions > 0 else 0.0,
            "overall_cpc": round(spend / clicks, 2) if clicks > 0 else 0.0,
            "overall_roas": round(revenue / spend, 2) if spend > 0 else 0.0,
        }
    finally:
        conn.close()
