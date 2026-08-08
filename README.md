# Recon API

A real backend that runs recon tools against a target and **persists the
results** — every domain you scan keeps its own organized history (subdomains,
URLs, IPs, etc.), so clicking a target shows everything ever gathered about it
without re-scanning.

> **Only scan domains you're authorized to test.**

## How it's organized

- **`db.py`** — SQLite storage. Two tables: `targets` (one row per domain,
  with a status: `idle` / `queued` / `running` / `done`) and `results` (one
  row per discovered item, tagged with `category` + `tool`, deduped
  automatically via a unique constraint).
- **`main.py`** — FastAPI app. Scanning runs as a background task so the
  HTTP request returns instantly; the frontend polls for status.
- **`core/` + `modules/`** — same recon engine as the standalone framework
  (subfinder, amass, crt.sh, etc.), reused as-is.
- **`static/index.html`** — the UI: enter a domain + pick categories + scan;
  the target list on the left shows every domain you've ever scanned, click
  one to see its results grouped by category on the right.

## Run locally

```bash
pip install -r requirements.txt
uvicorn main:app --reload
```

Open `http://localhost:8000` — the API and the frontend are served from the
same app.

Install whichever CLI recon tools you want available (all optional — missing
ones are skipped automatically):

```bash
go install -v github.com/projectdiscovery/subfinder/v2/cmd/subfinder@latest
go install -v github.com/tomnomnom/assetfinder@latest
go install -v github.com/projectdiscovery/httpx/cmd/httpx@latest
# ...see the Dockerfile for the full list
```

## API

```
POST   /api/scan              {"domain": "example.com", "categories": ["subdomains","urls"]}
GET    /api/targets            -> every scanned target + result counts + status
GET    /api/targets/{domain}   -> full results for one target, grouped by category
DELETE /api/targets/{domain}   -> forget a target and its results
```

`categories` accepts any of: `domains`, `subdomains`, `urls`, `ips`,
`dns-enum`, `reverse-dns`, `cert-transparency`, `live-hosts`, `osint`, `asn`,
`port-scan`. Omit it to default to `["subdomains", "urls"]`.

## Deploying somewhere that actually runs the tools

Netlify only serves static files — it can't run `subfinder`/`amass` as
subprocesses. You need a host that runs a real container/process:

### Railway (Docker-based, straightforward)
1. Push this folder to a GitHub repo.
2. In Railway: **New Project → Deploy from GitHub repo**.
3. Railway detects the `Dockerfile` automatically and builds it (this
   installs Go + the recon tools — first build takes a few minutes).
4. Once deployed, Railway gives you a public `*.up.railway.app` URL.

### Render
1. Push to GitHub.
2. **New → Web Service**, connect the repo, environment: **Docker**.
3. Render builds from the `Dockerfile` and gives you a public URL.

### Fly.io
```bash
fly launch   # detects the Dockerfile, asks a few questions
fly deploy
```

All three have free tiers sufficient for a graduation-project demo. Whichever
you pick, the `Dockerfile` is what actually installs the tools — without it
(e.g. deploying just `main.py` to a buildpack host without Go), the tools
stay missing and only the built-in `crt.sh`/`CertSpotter` cert-transparency
lookups will return real data.

## Notes on scale

- SQLite is fine for a single-instance deploy (one file, no separate DB
  server). If you outgrow it, swap `db.py`'s `sqlite3` calls for Postgres —
  the schema is simple enough to port directly.
- Long scans (e.g. `--all-categories` with brute-force tools) can take
  minutes; the background-task + polling pattern already handles that, but
  consider a job queue (Celery/RQ) if you need multiple concurrent scans.
