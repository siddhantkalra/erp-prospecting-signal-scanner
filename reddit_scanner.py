"""
ERP Reddit Signal Scanner
==========================
Scans Reddit for posts matching 4 ERP buying signal types.
Uses Reddit's public JSON API — no account, no API key needed.

Output: output/reddit_signals_YYYY-MM-DD.csv

Usage:
    python reddit_scanner.py

Requirements:
    pip install requests
"""

import csv
import os
import time
from collections import Counter
from datetime import datetime, timezone

import requests

from config import (
    REDDIT_TIME_FILTER,
    REDDIT_POSTS_PER_QUERY,
    SUBREDDITS,
    SIGNAL_KEYWORDS,
)

SIGNAL_LABELS = {
    "evaluating_implementing": "Evaluating / Implementing ERP",
    "netsuite_support_rescue": "NetSuite Support / Rescue Needed",
    "erp_migration":           "ERP Migration Signal",
    "bad_netsuite_partner":    "Unhappy with NetSuite Partner",
}

HEADERS = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"}

# All target subreddits joined for a single multi-sub search per keyword
MULTI_SUB = "+".join(SUBREDDITS)


def reddit_search(query: str, subreddit: str, limit: int = 50,
                  time_filter: str = "month") -> list[dict]:
    url = f"https://www.reddit.com/r/{subreddit}/search.json"
    params = {"q": query, "restrict_sr": 1, "sort": "new",
              "t": time_filter, "limit": limit}
    try:
        resp = requests.get(url, params=params, headers=HEADERS, timeout=10)
        if resp.status_code == 429:
            print("  [rate limited — waiting 60s]", flush=True)
            time.sleep(60)
            resp = requests.get(url, params=params, headers=HEADERS, timeout=10)
        if resp.status_code != 200:
            return []
        return [c["data"] for c in resp.json().get("data", {}).get("children", [])]
    except Exception as e:
        print(f"  [error: {e}]", flush=True)
        return []


def score_relevance(title: str, body: str, keywords: list[str]) -> int:
    text = (title + " " + body).lower()
    return sum(1 for kw in keywords if kw.lower() in text)


def scan_reddit() -> list[dict]:
    print("=" * 60, flush=True)
    print("ERP Reddit Signal Scanner", flush=True)
    print("=" * 60, flush=True)

    os.makedirs("output", exist_ok=True)
    seen_ids: set[str] = set()
    results: list[dict] = []

    for signal_type, keywords in SIGNAL_KEYWORDS.items():
        label = SIGNAL_LABELS.get(signal_type, signal_type)
        print(f"\n[{label}]", flush=True)

        for keyword in keywords:
            print(f"  '{keyword}' ...", end=" ", flush=True)

            # One request covers all target subreddits at once
            posts = reddit_search(
                query=keyword,
                subreddit=MULTI_SUB,
                limit=REDDIT_POSTS_PER_QUERY,
                time_filter=REDDIT_TIME_FILTER,
            )

            batch = 0
            for post in posts:
                post_id = post.get("id", "")
                if not post_id or post_id in seen_ids:
                    continue
                seen_ids.add(post_id)

                body = post.get("selftext", "").strip()
                if body in ("[removed]", "[deleted]"):
                    body = ""

                results.append({
                    "signal_type":     signal_type,
                    "signal_label":    label,
                    "keyword_matched": keyword,
                    "relevance_score": score_relevance(post.get("title", ""), body, keywords),
                    "subreddit":       post.get("subreddit", ""),
                    "title":           post.get("title", ""),
                    "body_excerpt":    body[:400].replace("\n", " "),
                    "url":             "https://reddit.com" + post.get("permalink", ""),
                    "author":          post.get("author", "[deleted]"),
                    "posted_date":     datetime.fromtimestamp(
                                           post.get("created_utc", 0), tz=timezone.utc
                                       ).strftime("%Y-%m-%d"),
                    "upvotes":         post.get("score", 0),
                    "comments":        post.get("num_comments", 0),
                    "flair":           post.get("link_flair_text") or "",
                })
                batch += 1

            print(f"{batch} new posts", flush=True)
            time.sleep(2.5)

    results.sort(key=lambda x: x["relevance_score"], reverse=True)

    today = datetime.now().strftime("%Y-%m-%d")
    outfile = os.path.join("output", f"reddit_signals_{today}.csv")

    fieldnames = [
        "signal_type", "signal_label", "keyword_matched", "relevance_score",
        "subreddit", "title", "body_excerpt", "url", "author",
        "posted_date", "upvotes", "comments", "flair",
    ]
    with open(outfile, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(results)

    print("\n" + "=" * 60, flush=True)
    print(f"Done. {len(results)} signals written to: {outfile}", flush=True)
    print("=" * 60, flush=True)

    counts = Counter(r["signal_type"] for r in results)
    for stype, count in counts.most_common():
        print(f"  {SIGNAL_LABELS.get(stype, stype)}: {count}", flush=True)

    return results


if __name__ == "__main__":
    scan_reddit()
