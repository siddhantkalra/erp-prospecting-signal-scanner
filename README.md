# ERP Prospecting Signal Scanner

A self-hosted web app for outbound prospecting. Scans Reddit and job boards for companies showing ERP buying signals, enriches results with company info and decision maker contacts, and surfaces them in a sortable, filterable dashboard.

---

## What It Does

Monitors two signal sources:

**Reddit Scanner** — searches 10 ERP subreddits for posts matching 4 buying signal types:
- Companies evaluating or implementing NetSuite / Dynamics 365
- Existing NetSuite users needing support or rescue
- Companies unhappy with their current ERP and looking to migrate
- Companies unhappy with their current NetSuite partner

**Job Scanner** — finds job postings (NetSuite Administrator, ERP Implementation Manager, etc.) that signal a company is actively implementing or struggling with ERP. Enriches each result with company website and decision maker (CFO, VP Finance, CIO) via web search.

All results surface in a sortable, filterable table with one-click CSV export.

---

## Stack

- **Backend**: Python / Flask
- **Scraping**: Reddit public JSON API (no auth required), DuckDuckGo search (`ddgs`)
- **Frontend**: Vanilla JS + [Tabulator.js](https://tabulator.info) (CDN)
- **Deployment**: Railway

---

## Local Setup

**Requirements:** Python 3.10+

```bash
# 1. Clone the repo
git clone https://github.com/siddhantkalra/sales-prospecting-signal-scanner.git
cd sales-prospecting-signal-scanner

# 2. Install dependencies
pip3 install -r requirements.txt

# 3. Run
python3 app.py
```

Open **http://localhost:8080** in your browser. No API keys, no accounts, no configuration needed.

---

## Usage

1. Click **Reddit Scanner** or **Job Scanner** in the sidebar to run a scan
2. Live output streams to the log panel while scanning
3. Results auto-load when complete — sorted by relevance score by default
4. Use the **Signal Type** dropdown and **search bar** to filter
5. Click **↓ Export CSV** to download the full result set
6. Results persist between sessions (stored in `output/` as dated CSVs)

**Scan times:**
- Reddit Scanner: ~1 minute (63 keywords across 10 subreddits)
- Job Scanner: ~3 minutes (16 queries + per-company enrichment)

---

## Keyword Configuration

All keywords live in `config.py`. To add a signal keyword, edit the relevant list under `SIGNAL_KEYWORDS` (Reddit) or `JOB_QUERIES` (jobs).

```python
SIGNAL_KEYWORDS = {
    "evaluating_implementing": [
        "looking at NetSuite",
        "outgrowing QuickBooks",
        # add more here
    ],
    ...
}
```

---

## Deploying to Railway

Railway gives you a permanent URL your whole team can access — always-on, no laptop required.

### 1. Push to GitHub

```bash
git init
git add .
git commit -m "initial commit"
git remote add origin https://github.com/siddhantkalra/sales-prospecting-signal-scanner.git
git push -u origin main
```

### 2. Deploy on Railway

1. Go to [railway.app](https://railway.app) → **New Project** → **Deploy from GitHub repo**
2. Select this repo — Railway auto-detects Python and deploys
3. Open the generated URL — the app is live

### 3. Add a Persistent Volume (keeps results across restarts)

1. Railway dashboard → your service → **Volumes**
2. Add volume → mount path: `/app/output`
3. Redeploy

### 4. Optional: Custom Domain

Railway dashboard → your service → **Settings** → **Domains**.

---

## Project Structure

```
sales-prospecting-signal-scanner/
├── app.py               # Flask app + full frontend (single file)
├── reddit_scanner.py    # Reddit signal scanner
├── job_scanner.py       # Job posting scanner + enrichment
├── config.py            # All keywords and settings
├── requirements.txt     # Python dependencies
├── Procfile             # Start command
├── railway.json         # Railway deployment config
├── .gitignore
└── output/              # Scan results (gitignored, persisted via volume)
```

---

## Output Format

### Reddit Signals

| Column | Description |
|--------|-------------|
| `relevance_score` | Signal keyword match count — higher = warmer lead |
| `signal_type` | `evaluating_implementing` / `netsuite_support_rescue` / `erp_migration` / `bad_netsuite_partner` |
| `subreddit` | Source subreddit |
| `title` | Post title (links to original post) |
| `body_excerpt` | First 400 chars of post body |
| `author` | Reddit username (links to profile) |
| `posted_date` | Date posted |
| `upvotes` / `comments` | Engagement metrics |

### Job Signals

| Column | Description |
|--------|-------------|
| `company` | Company name extracted from posting |
| `job_title` | Full job title (links to posting) |
| `decision_maker` | Name of CFO / VP Finance / CIO found via web search |
| `dm_title` | Their title |
| `dm_linkedin_url` | LinkedIn profile |
| `company_website` | Company website |
| `enrichment_notes` | Flagged `"Needs manual lookup"` if DM not auto-found |
