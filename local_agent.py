#!/usr/bin/env python3
"""
Local Scanner Agent
===================
Run this on your Mac so that scans triggered from the Railway dashboard
execute locally (avoiding cloud IP blocks) and stream logs + results back
to Railway in real time.

Setup:
    pip3 install requests

Usage:
    python3 local_agent.py

    Or override the Railway URL:
    python3 local_agent.py --railway-url https://your-app.up.railway.app

    Or set env var and run:
    export RAILWAY_URL=https://your-app.up.railway.app
    python3 local_agent.py

How it works:
    1. Polls Railway every 2 s for pending scan jobs
    2. When a job appears, runs the scanner locally (reddit_scanner.py or job_scanner.py)
    3. Streams each log line back to Railway → your browser sees them live
    4. When done, uploads the output CSV to Railway → results appear in the dashboard
"""

import argparse
import os
import subprocess
import sys
import threading
import time
from glob import glob
from pathlib import Path
from typing import Optional, Set

import requests

# ── Config ────────────────────────────────────────────────────────────────────

DEFAULT_RAILWAY_URL = "https://web-production-f42c.up.railway.app"
POLL_INTERVAL       = 2     # seconds between polls for new jobs
SCRIPT_DIR          = Path(__file__).parent

# ── HTTP helpers ──────────────────────────────────────────────────────────────

def _post(url: str, **kwargs) -> Optional[requests.Response]:
    try:
        return requests.post(url, timeout=15, **kwargs)
    except Exception as e:
        print(f"  [agent] POST failed {url}: {e}")
        return None

def _get(url: str, **kwargs) -> Optional[requests.Response]:
    try:
        return requests.get(url, timeout=10, **kwargs)
    except Exception as e:
        print(f"  [agent] GET failed {url}: {e}")
        return None

# ── Job execution ──────────────────────────────────────────────────────────────

def run_job(railway_url: str, job_id: str, scanner: str) -> None:
    scripts = {
        "reddit": "reddit_scanner.py",
        "jobs":   "job_scanner.py",
    }
    script = scripts.get(scanner)
    if not script:
        _post(f"{railway_url}/api/jobs/{job_id}/complete",
              json={"success": False, "exit_code": 1})
        return

    # Tell Railway we've started
    _post(f"{railway_url}/api/jobs/{job_id}/start")
    _post(f"{railway_url}/api/jobs/{job_id}/log",
          json={"line": f"[local] Starting {scanner} scanner…"})

    script_path = SCRIPT_DIR / script
    proc = subprocess.Popen(
        [sys.executable, "-u", str(script_path)],
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        cwd=str(SCRIPT_DIR),
        bufsize=1,
    )

    # Stream log lines to Railway
    for raw_line in proc.stdout:
        line = raw_line.rstrip()
        print(f"  {line}")                                  # echo locally
        _post(f"{railway_url}/api/jobs/{job_id}/log", json={"line": line})

    proc.wait()
    success = proc.returncode == 0

    # Upload the output CSV to Railway
    patterns = {
        "reddit": "reddit_signals_*.csv",
        "jobs":   "job_signals_*.csv",
    }
    output_dir = SCRIPT_DIR / "output"
    matches = sorted(glob(str(output_dir / patterns[scanner])), reverse=True)

    if matches and success:
        csv_path = matches[0]
        filename = os.path.basename(csv_path)
        _post(f"{railway_url}/api/jobs/{job_id}/log",
              json={"line": f"[local] Uploading {filename} to Railway…"})
        try:
            with open(csv_path, "rb") as f:
                resp = _post(
                    f"{railway_url}/api/jobs/{job_id}/upload",
                    files={"file": (filename, f, "text/csv")},
                )
            if resp and resp.ok:
                _post(f"{railway_url}/api/jobs/{job_id}/log",
                      json={"line": "[local] ✓ Upload complete — results now live on Railway."})
            else:
                _post(f"{railway_url}/api/jobs/{job_id}/log",
                      json={"line": f"[local] ✗ Upload failed: {resp.status_code if resp else 'no response'}"})
        except Exception as e:
            _post(f"{railway_url}/api/jobs/{job_id}/log",
                  json={"line": f"[local] Upload error: {e}"})
    elif not matches:
        _post(f"{railway_url}/api/jobs/{job_id}/log",
              json={"line": "[local] No output CSV found."})

    # Signal completion
    _post(
        f"{railway_url}/api/jobs/{job_id}/complete",
        json={
            "success":     success,
            "exit_code":   proc.returncode,
            "result_file": os.path.basename(matches[0]) if matches else None,
        },
    )

    status = "✓ done" if success else f"✗ failed (exit={proc.returncode})"
    print(f"\n  [agent] Job {job_id} {status}\n")

# ── Main polling loop ─────────────────────────────────────────────────────────

def main() -> None:
    parser = argparse.ArgumentParser(description="Local Scanner Agent")
    parser.add_argument(
        "--railway-url",
        default=os.environ.get("RAILWAY_URL", DEFAULT_RAILWAY_URL),
        help="Base URL of your Railway app",
    )
    args   = parser.parse_args()
    url    = args.railway_url.rstrip("/")

    print()
    print("  ╔══════════════════════════════════════════════╗")
    print("  ║         Local Scanner Agent                  ║")
    print("  ╠══════════════════════════════════════════════╣")
    print(f"  ║  Railway: {url:<42}║")
    print("  ║  Polling every 2 s for queued jobs           ║")
    print("  ║  Press Ctrl+C to stop                        ║")
    print("  ╚══════════════════════════════════════════════╝")
    print()

    active_jobs: Set[str] = set()

    while True:
        resp = _get(f"{url}/api/jobs/pending")
        if resp and resp.ok:
            for job in resp.json():
                job_id  = job["job_id"]
                scanner = job["scanner"]
                if job_id not in active_jobs:
                    active_jobs.add(job_id)
                    print(f"  [agent] Picked up job {job_id} ({scanner})")
                    t = threading.Thread(
                        target=run_job,
                        args=(url, job_id, scanner),
                        daemon=True,
                    )
                    t.start()
        time.sleep(POLL_INTERVAL)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n  [agent] Stopped.")
