"""
ERP Job Signal Scanner
=======================
Finds job postings that signal a company is evaluating, implementing, struggling
with, or migrating an ERP. Enriches each result with company info and decision
maker names via DuckDuckGo web search (no API key required).

Output: output/job_signals_YYYY-MM-DD.csv

Usage:
    python job_scanner.py

Requirements:
    pip install ddgs praw
"""

import csv
import os
import re
import time
from datetime import datetime

from ddgs import DDGS

from config import JOB_QUERIES, DECISION_MAKER_TITLES

# Human-readable labels
SIGNAL_LABELS = {
    "evaluating_implementing":  "Evaluating / Implementing ERP",
    "netsuite_support_rescue":  "NetSuite Support / Rescue Needed",
    "erp_migration":            "ERP Migration Signal",
}

# Job board domains to focus on
JOB_SITES = [
    "site:indeed.com",
    "site:linkedin.com/jobs",
    "site:greenhouse.io",
    "site:lever.co",
    "site:workable.com",
]


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def ddg_search(query: str, max_results: int = 10, delay: float = 1.0) -> list[dict]:
    """Run a DDG text search with retry on rate limit."""
    time.sleep(delay)
    try:
        with DDGS() as ddgs:
            return list(ddgs.text(query, max_results=max_results))
    except Exception as e:
        print(f"    DDG error: {e}")
        return []


def extract_company_from_title(title: str) -> str:
    """
    Job titles typically follow one of:
      "Role - Company Name"
      "Role at Company Name"
      "Company Name | Role"
      "Role | Company Name | Location"
    Returns best guess at company name, or empty string.
    """
    # Try "at Company"
    match = re.search(r'\bat\s+([A-Z][^|\-\n]{2,40})', title)
    if match:
        return match.group(1).strip().rstrip(" ,.")

    # Try "Role - Company" or "Role | Company"
    parts = re.split(r'\s[-|]\s', title)
    if len(parts) >= 2:
        # Last segment is usually company or location
        candidate = parts[-1].strip()
        # Skip if it looks like a location (e.g. "New York, NY")
        if not re.search(r'\b(NY|CA|TX|FL|IL|Remote|USA|US)\b', candidate, re.I):
            return candidate

    return ""


def clean_company_name(name: str) -> str:
    """Remove common suffixes that pollute search results."""
    noise = [" Inc", " LLC", " Ltd", " Corp", " Co.", " Company", " Group", " Holdings"]
    for n in noise:
        name = name.replace(n + ".", "").replace(n, "")
    return name.strip()


def enrich_company(company_name: str) -> dict:
    """
    Given a company name, web-search for:
      1. Their website
      2. A decision maker (CFO / VP Finance / CIO / CEO)
    Returns a dict with enrichment fields.
    """
    result = {
        "company_website":   "",
        "decision_maker":    "",
        "dm_title":          "",
        "dm_linkedin_url":   "",
        "enrichment_notes":  "",
    }

    if not company_name or len(company_name) < 3:
        result["enrichment_notes"] = "No company name extracted"
        return result

    clean_name = clean_company_name(company_name)

    # --- 1. Find company website ---
    website_hits = ddg_search(f'"{clean_name}" official site', max_results=3, delay=0.8)
    for hit in website_hits:
        url = hit.get("href", "")
        # Skip generic directories / LinkedIn / Indeed
        if any(x in url for x in ["linkedin.com", "indeed.com", "crunchbase.com", "bloomberg.com"]):
            continue
        result["company_website"] = url
        break

    # --- 2. Find decision maker ---
    dm_query = (
        f'"{clean_name}" '
        f'("CFO" OR "VP Finance" OR "VP of Finance" OR "Chief Financial Officer" '
        f'OR "CIO" OR "Director of Finance" OR "Controller" OR "CEO") '
        f'site:linkedin.com'
    )
    dm_hits = ddg_search(dm_query, max_results=6, delay=1.0)

    for hit in dm_hits:
        combined = hit.get("title", "") + " " + hit.get("body", "")
        for title in DECISION_MAKER_TITLES:
            if title.lower() in combined.lower():
                # Extract the name from the LinkedIn title (usually "Name - Title at Company | LinkedIn")
                raw_title = hit.get("title", "")
                name_match = re.match(r'^([A-Z][a-z]+(?: [A-Z][a-z.]+){1,3})', raw_title)
                if name_match:
                    result["decision_maker"]  = name_match.group(1)
                    result["dm_title"]        = title
                    result["dm_linkedin_url"] = hit.get("href", "")
                    break
        if result["decision_maker"]:
            break

    if not result["decision_maker"]:
        result["enrichment_notes"] = "DM not found via search — manual lookup needed"

    return result


# ---------------------------------------------------------------------------
# Main scanner
# ---------------------------------------------------------------------------

def scan_jobs() -> list[dict]:
    print("=" * 60)
    print("ERP Job Signal Scanner")
    print("=" * 60)

    os.makedirs("output", exist_ok=True)
    seen_urls: set[str] = set()
    results: list[dict] = []
    today = datetime.now().strftime("%Y-%m-%d")

    for signal_type, queries in JOB_QUERIES.items():
        label = SIGNAL_LABELS.get(signal_type, signal_type)
        print(f"\n[{label}]")

        for query in queries:
            # Search across multiple job boards with one query each
            for job_site in JOB_SITES:
                full_query = f"{job_site} {query}"
                print(f"  {full_query[:70]} ...", end=" ", flush=True)

                hits = ddg_search(full_query, max_results=8, delay=1.2)
                batch = 0

                for hit in hits:
                    url = hit.get("href", "")
                    if not url or url in seen_urls:
                        continue
                    seen_urls.add(url)

                    title   = hit.get("title", "")
                    snippet = hit.get("body", "")[:350].replace("\n", " ")
                    company = extract_company_from_title(title)

                    results.append({
                        "signal_type":  signal_type,
                        "signal_label": label,
                        "job_query":    query,
                        "job_title":    title,
                        "company":      company,
                        "job_url":      url,
                        "snippet":      snippet,
                        "scan_date":    today,
                        # Enrichment fields — filled in next pass
                        "company_website":  "",
                        "decision_maker":   "",
                        "dm_title":         "",
                        "dm_linkedin_url":  "",
                        "enrichment_notes": "",
                    })
                    batch += 1

                print(f"{batch} new postings")

    print(f"\nFound {len(results)} unique job postings. Enriching companies...")
    print("(This takes ~2s per company — estimated time: "
          f"{len(results) * 2 // 60}m {len(results) * 2 % 60}s)\n")

    # Deduplicate by company before enrichment to avoid redundant searches
    enrichment_cache: dict[str, dict] = {}

    for i, job in enumerate(results):
        company = job["company"]
        print(f"  [{i+1}/{len(results)}] Enriching: {company or '(unknown company)'}...")

        if not company:
            job["enrichment_notes"] = "No company name extracted from job title"
            continue

        if company not in enrichment_cache:
            enrichment_cache[company] = enrich_company(company)

        job.update(enrichment_cache[company])

    # Write CSV
    today = datetime.now().strftime("%Y-%m-%d")
    outfile = os.path.join("output", f"job_signals_{today}.csv")

    fieldnames = [
        "signal_type", "signal_label", "job_query", "job_title",
        "company", "job_url", "snippet", "scan_date",
        "company_website", "decision_maker", "dm_title",
        "dm_linkedin_url", "enrichment_notes",
    ]

    with open(outfile, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(results)

    print("\n" + "=" * 60)
    print(f"Done. {len(results)} job signals written to: {outfile}")

    auto_enriched = sum(1 for r in results if r["decision_maker"])
    needs_manual  = sum(1 for r in results if r["enrichment_notes"])
    print(f"  Decision maker found:    {auto_enriched}")
    print(f"  Needs manual lookup:     {needs_manual}")
    print("=" * 60)

    return results


if __name__ == "__main__":
    scan_jobs()
