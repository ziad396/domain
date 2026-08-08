#!/usr/bin/env python3
"""
Recon API — runs real recon tools against a target and persists the
results so each domain can be revisited later without re-scanning.

IMPORTANT: only scan domains you're authorized to test.

Endpoints:
    POST /api/scan          {"domain": "example.com", "categories": ["subdomains","urls"]}
    GET  /api/targets       -> list every scanned target with counts
    GET  /api/targets/{d}   -> full stored results for one target, grouped by category
    DELETE /api/targets/{d} -> forget a target and its results
"""

import os
from fastapi import FastAPI, BackgroundTasks, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel

import db
from core.config import ALL_CATEGORIES
from modules.generic import gather_category
from modules.subdomains import gather_subdomains
from modules.urls import gather_urls

app = FastAPI(title="Recon API")

VALID_CATEGORIES = list(ALL_CATEGORIES.keys())


class ScanRequest(BaseModel):
    domain: str
    categories: list[str] | None = None  # None = run all


@app.on_event("startup")
def startup():
    db.init_db()


def run_scan(domain: str, categories: list[str]):
    db.set_target_status(domain, "running")
    try:
        for category in categories:
            if category == "subdomains":
                results = gather_subdomains(domain)
            elif category == "urls":
                results = gather_urls(domain)
            else:
                results = gather_category(category, ALL_CATEGORIES[category], domain)
            db.save_results(domain, category, results)
    finally:
        db.set_target_status(domain, "done")


@app.post("/api/scan")
def start_scan(req: ScanRequest, background_tasks: BackgroundTasks):
    domain = req.domain.strip().lower()
    if not domain:
        raise HTTPException(400, "domain is required")

    categories = req.categories or ["subdomains", "urls"]
    invalid = [c for c in categories if c not in VALID_CATEGORIES]
    if invalid:
        raise HTTPException(400, f"unknown categories: {invalid}. valid: {VALID_CATEGORIES}")

    db.get_or_create_target(domain)
    db.set_target_status(domain, "queued")
    background_tasks.add_task(run_scan, domain, categories)
    return {"domain": domain, "status": "queued", "categories": categories}


@app.get("/api/targets")
def get_targets():
    return db.list_targets()


@app.get("/api/targets/{domain}")
def get_target(domain: str):
    result = db.get_target_results(domain.strip().lower())
    if result is None:
        raise HTTPException(404, "target not found — scan it first with POST /api/scan")
    return result


@app.delete("/api/targets/{domain}")
def remove_target(domain: str):
    ok = db.delete_target(domain.strip().lower())
    if not ok:
        raise HTTPException(404, "target not found")
    return {"deleted": domain}


@app.get("/")
def serve_index():
    return FileResponse(os.path.join("static", "index.html"))


app.mount("/static", StaticFiles(directory="static"), name="static")
