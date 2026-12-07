import os
from contextlib import contextmanager
from typing import Optional

import psycopg
from fastapi import FastAPI, HTTPException, Query
from psycopg.conninfo import make_conninfo
from psycopg.rows import dict_row
from pydantic import BaseModel, Field

app = FastAPI(title="Property Listings API", version="0.1.0")

SCHEMA = """
CREATE TABLE IF NOT EXISTS listings (
    id            BIGSERIAL PRIMARY KEY,
    title         TEXT        NOT NULL,
    city          TEXT        NOT NULL,
    property_type TEXT        NOT NULL DEFAULT 'condo',
    bedrooms      INT         NOT NULL DEFAULT 1,
    price         BIGINT      NOT NULL CHECK (price > 0),
    description   TEXT,
    created_at    TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_listings_city ON listings (city);
"""

_schema_ready = False


def conninfo() -> str:
    return make_conninfo(
        host=os.getenv("DB_HOST", "localhost"),
        port=os.getenv("DB_PORT", "5432"),
        dbname=os.getenv("DB_NAME", "property"),
        user=os.getenv("DB_USER", "property"),
        password=os.getenv("DB_PASSWORD", ""),
        connect_timeout=3,
    )


@contextmanager
def get_conn():
    """Open a connection; create the schema on first use."""
    global _schema_ready
    with psycopg.connect(conninfo(), row_factory=dict_row) as conn:
        if not _schema_ready:
            conn.execute(SCHEMA)
            conn.commit()
            _schema_ready = True
        yield conn


class ListingIn(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    city: str = Field(min_length=1, max_length=100)
    property_type: str = Field(default="condo", max_length=50)
    bedrooms: int = Field(default=1, ge=0, le=50)
    price: int = Field(gt=0)
    description: Optional[str] = None


@app.get("/healthz")
def healthz():
    """Liveness: process is up (no DB check)."""
    return {"status": "ok"}


@app.get("/readyz")
def readyz():
    """Readiness: DB reachable."""
    try:
        with get_conn() as conn:
            conn.execute("SELECT 1")
    except Exception as exc:
        raise HTTPException(status_code=503, detail=f"db not ready: {exc.__class__.__name__}")
    return {"status": "ready"}


@app.post("/listings", status_code=201)
def create_listing(item: ListingIn):
    with get_conn() as conn:
        row = conn.execute(
            """INSERT INTO listings (title, city, property_type, bedrooms, price, description)
               VALUES (%s, %s, %s, %s, %s, %s) RETURNING *""",
            (item.title, item.city, item.property_type, item.bedrooms, item.price, item.description),
        ).fetchone()
    return row


@app.get("/listings")
def list_listings(
    city: Optional[str] = None,
    max_price: Optional[int] = Query(default=None, gt=0),
    limit: int = Query(default=20, ge=1, le=100),
):
    sql = "SELECT * FROM listings WHERE TRUE"
    params: list = []
    if city:
        sql += " AND city ILIKE %s"
        params.append(city)
    if max_price:
        sql += " AND price <= %s"
        params.append(max_price)
    sql += " ORDER BY id DESC LIMIT %s"
    params.append(limit)
    with get_conn() as conn:
        return conn.execute(sql, params).fetchall()


@app.get("/listings/{listing_id}")
def get_listing(listing_id: int):
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM listings WHERE id = %s", (listing_id,)).fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="listing not found")
    return row


@app.delete("/listings/{listing_id}", status_code=204)
def delete_listing(listing_id: int):
    with get_conn() as conn:
        cur = conn.execute("DELETE FROM listings WHERE id = %s", (listing_id,))
        if cur.rowcount == 0:
            raise HTTPException(status_code=404, detail="listing not found")
