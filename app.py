"""
ERP Prospecting Signal Scanner — Dashboard
==========================================
Run:  python app.py
Open: http://localhost:8080
"""

import csv
import glob
import json
import os
import subprocess

from flask import Flask, Response, jsonify, send_file

app = Flask(__name__)
BASE_DIR      = os.path.dirname(os.path.abspath(__file__))
OUTPUT_DIR    = os.path.join(BASE_DIR, "output")
running_procs = {}   # tracks active subprocesses keyed by scanner name

# ─── Routes ───────────────────────────────────────────────────────────────────

@app.route("/")
def index():
    return HTML

@app.route("/run/<scanner>")
def run_scanner(scanner):
    scripts = {"reddit": "reddit_scanner.py", "jobs": "job_scanner.py"}
    if scanner not in scripts:
        return "Not found", 404
    script = os.path.join(BASE_DIR, scripts[scanner])

    def generate():
        proc = subprocess.Popen(
            ["python3", "-u", script],
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            cwd=BASE_DIR,
            bufsize=1,
        )
        running_procs[scanner] = proc
        for line in proc.stdout:
            yield f"data: {json.dumps({'line': line.rstrip()})}\n\n"
        proc.wait()
        running_procs.pop(scanner, None)
        yield f"data: {json.dumps({'done': True, 'code': proc.returncode})}\n\n"

    return Response(
        generate(),
        mimetype="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )

@app.route("/results/<scanner>")
def get_results(scanner):
    patterns = {
        "reddit": "reddit_signals_*.csv",
        "jobs":   "job_signals_*.csv",
    }
    if scanner not in patterns:
        return jsonify({"rows": [], "file": None})
    files = sorted(glob.glob(os.path.join(OUTPUT_DIR, patterns[scanner])), reverse=True)
    if not files:
        return jsonify({"rows": [], "file": None})
    with open(files[0], newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    return jsonify({"rows": rows, "file": os.path.basename(files[0])})

@app.route("/export/<scanner>")
def export(scanner):
    patterns = {"reddit": "reddit_signals_*.csv", "jobs": "job_signals_*.csv"}
    if scanner not in patterns:
        return "Not found", 404
    files = sorted(glob.glob(os.path.join(OUTPUT_DIR, patterns[scanner])), reverse=True)
    if not files:
        return "No results yet", 404
    return send_file(files[0], as_attachment=True)

@app.route("/stop/<scanner>")
def stop_scanner(scanner):
    proc = running_procs.get(scanner)
    if proc and proc.poll() is None:
        proc.terminate()
        running_procs.pop(scanner, None)
        return jsonify({"stopped": True})
    return jsonify({"stopped": False})


# ─── Frontend ─────────────────────────────────────────────────────────────────

HTML = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<title>ERP Prospecting Signal Scanner</title>
<link href="https://unpkg.com/tabulator-tables@5.5.4/dist/css/tabulator_midnight.min.css" rel="stylesheet">
<script src="https://unpkg.com/tabulator-tables@5.5.4/dist/js/tabulator.min.js"></script>
<style>
:root {
  --bg:       #0d1117;
  --surface:  #161b22;
  --surface2: #21262d;
  --border:   #30363d;
  --text:     #e6edf3;
  --muted:    #8b949e;
  --blue:     #58a6ff;
  --green:    #3fb950;
  --red:      #f85149;
  --orange:   #d29922;
  --purple:   #bc8cff;
}
* { box-sizing: border-box; margin: 0; padding: 0; }
html, body { height: 100%; font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
             background: var(--bg); color: var(--text); font-size: 13px; overflow: hidden; }

/* ── Layout ── */
.app    { display: flex; flex-direction: column; height: 100vh; }
.header { background: var(--surface); border-bottom: 1px solid var(--border);
          padding: 11px 18px; display: flex; align-items: center;
          justify-content: space-between; flex-shrink: 0; }
.header-title { font-size: 14px; font-weight: 600; }
.header-sub   { font-size: 11px; color: var(--muted); margin-top: 2px; }
.body   { display: flex; flex: 1; overflow: hidden; }

/* ── Sidebar ── */
.sidebar { width: 210px; background: var(--surface); border-right: 1px solid var(--border);
           display: flex; flex-direction: column; flex-shrink: 0; overflow: hidden; }
.sb-section { padding: 12px 14px; border-bottom: 1px solid var(--border); }
.sb-label   { font-size: 10px; text-transform: uppercase; letter-spacing: .08em;
              color: var(--muted); margin-bottom: 9px; font-weight: 600; }

/* ── Scan Buttons ── */
.scan-btn { display: flex; align-items: center; gap: 8px; width: 100%;
            background: var(--surface2); border: 1px solid var(--border);
            color: var(--text); padding: 9px 10px; border-radius: 6px;
            cursor: pointer; margin-bottom: 7px; text-align: left;
            transition: border-color .15s; font-size: 13px; }
.scan-btn:last-child { margin-bottom: 0; }
.scan-btn:hover:not(:disabled) { border-color: var(--blue); }
.scan-btn:disabled { opacity: .5; cursor: not-allowed; }
.scan-btn.running  { border-color: var(--orange); }
.btn-content { flex: 1; }
.btn-name    { font-weight: 500; font-size: 12px; }
.btn-meta    { font-size: 10px; color: var(--muted); margin-top: 2px; }
.btn-dot     { font-size: 11px; }
.dot-idle    { color: var(--muted); }
.dot-running { color: var(--orange); }
.dot-done    { color: var(--green); }
.dot-error   { color: var(--red); }

/* ── Log ── */
.log-wrap  { flex: 1; display: flex; flex-direction: column; overflow: hidden; min-height: 0; }
.log-head  { padding: 10px 14px 6px; border-top: 1px solid var(--border);
             font-size: 10px; text-transform: uppercase; letter-spacing: .08em;
             color: var(--muted); font-weight: 600; flex-shrink: 0; }
.log-body  { flex: 1; overflow-y: auto; padding: 6px 14px 12px;
             font-family: 'SF Mono', 'Monaco', 'Consolas', monospace;
             font-size: 10px; line-height: 1.65; color: var(--muted); }
.log-body p { white-space: pre-wrap; word-break: break-all; }
.l-ok  { color: var(--green) !important; }
.l-err { color: var(--red)   !important; }
.l-sep { color: var(--blue)  !important; }

/* ── Main ── */
.main { flex: 1; display: flex; flex-direction: column; overflow: hidden; min-width: 0; }

/* ── Tabs ── */
.tabs { display: flex; border-bottom: 1px solid var(--border);
        background: var(--surface); padding: 0 14px; flex-shrink: 0; }
.tab  { padding: 9px 14px; cursor: pointer; border-bottom: 2px solid transparent;
        color: var(--muted); font-size: 13px; font-weight: 500;
        display: flex; align-items: center; gap: 6px; transition: color .15s; }
.tab:hover { color: var(--text); }
.tab.active { color: var(--blue); border-bottom-color: var(--blue); }
.tab-count  { background: var(--surface2); color: var(--muted);
              border-radius: 10px; padding: 1px 7px; font-size: 10px; font-weight: 600; }
.tab.active .tab-count { background: #1f3558; color: var(--blue); }

/* ── Toolbar ── */
.toolbar { display: flex; align-items: center; gap: 8px; padding: 8px 14px;
           border-bottom: 1px solid var(--border); background: var(--surface);
           flex-shrink: 0; flex-wrap: wrap; }
.toolbar select, .toolbar input {
  background: var(--surface2); border: 1px solid var(--border); color: var(--text);
  padding: 5px 9px; border-radius: 5px; font-size: 12px; outline: none; }
.toolbar select:focus, .toolbar input:focus { border-color: var(--blue); }
.toolbar input { width: 220px; }
.tb-spacer  { flex: 1; }
.file-label { font-size: 11px; color: var(--muted); }
.export-btn { background: var(--surface2); border: 1px solid var(--border);
              color: var(--text); padding: 5px 11px; border-radius: 5px;
              cursor: pointer; font-size: 12px; display: flex; align-items: center; gap: 4px; }
.export-btn:hover { border-color: var(--green); color: var(--green); }
.stop-btn { display: none; width: 100%; background: #2d1a1a; border: 1px solid var(--red);
            color: var(--red); padding: 6px 10px; border-radius: 6px; cursor: pointer;
            font-size: 12px; font-weight: 500; margin-top: 4px; transition: background .15s; }
.stop-btn:hover { background: #3d2020; }

/* ── Panels ── */
.panel        { display: none; flex-direction: column; flex: 1; overflow: hidden; min-height: 0; }
.panel.active { display: flex; }
.tbl-wrap     { flex: 1; overflow: hidden; position: relative; }
.tbl-wrap > div[id^="tbl-"] { position: absolute; inset: 0; }

/* ── Empty state ── */
.empty { display: flex; flex-direction: column; align-items: center;
         justify-content: center; height: 100%; color: var(--muted);
         text-align: center; gap: 7px; }
.empty-icon  { font-size: 34px; opacity: .35; }
.empty-title { font-size: 14px; color: var(--text); }
.empty-sub   { font-size: 12px; }

/* ── Tabulator overrides ── */
.tabulator                              { border: none !important; background: var(--bg) !important; }
.tabulator .tabulator-header            { background: var(--surface2) !important; border-bottom: 1px solid var(--border) !important; }
.tabulator .tabulator-header .tabulator-col { background: var(--surface2) !important; border-right: 1px solid var(--border) !important;
                                          color: var(--muted) !important; font-size: 10px !important;
                                          font-weight: 700 !important; text-transform: uppercase; letter-spacing: .05em; }
.tabulator-row                          { background: var(--bg) !important; border-bottom: 1px solid var(--border) !important; }
.tabulator-row:nth-child(even)          { background: #0d1117 !important; }
.tabulator-row:hover                    { background: var(--surface) !important; }
.tabulator-row .tabulator-cell          { border-right: 1px solid var(--border) !important;
                                          color: var(--text) !important; padding: 7px 10px !important;
                                          font-size: 12px !important; vertical-align: middle; }
.tabulator-footer                       { background: var(--surface) !important; border-top: 1px solid var(--border) !important; }
.tabulator .tabulator-footer .tabulator-page { background: var(--surface2) !important; border: 1px solid var(--border) !important; color: var(--muted) !important; margin: 2px; border-radius: 4px; }
.tabulator .tabulator-footer .tabulator-page.active { background: var(--blue) !important; color: #fff !important; border-color: var(--blue) !important; }
.tabulator .tabulator-footer .tabulator-page-size { background: var(--surface2) !important; border: 1px solid var(--border) !important; color: var(--muted) !important; }
.tabulator-header-filter input, .tabulator-header-filter select {
  background: var(--surface) !important; border: 1px solid var(--border) !important;
  color: var(--text) !important; font-size: 10px !important; }
.tabulator-col-sorter { color: var(--muted) !important; }
.tabulator-col.tabulator-col-sorted .tabulator-col-sorter { color: var(--blue) !important; }

@keyframes pulse { 0%,100%{opacity:1} 50%{opacity:.3} }
.pulsing { animation: pulse 1.2s ease-in-out infinite; }
</style>
</head>
<body>
<div class="app">

  <!-- Header -->
  <div class="header">
    <div>
      <div class="header-title">🔍 ERP Prospecting Signal Scanner</div>
      <div class="header-sub">Reddit Signals &amp; Job Signals</div>
    </div>
    <div id="last-updated" style="font-size:11px;color:var(--muted)"></div>
  </div>

  <div class="body">

    <!-- Sidebar -->
    <div class="sidebar">
      <div class="sb-section">
        <div class="sb-label">Scanners</div>

        <button class="scan-btn" id="btn-reddit" onclick="startScan('reddit')">
          <span style="font-size:15px">📡</span>
          <div class="btn-content">
            <div class="btn-name">Reddit Scanner</div>
            <div class="btn-meta">63 keywords · ~2.5 min</div>
          </div>
          <span class="btn-dot dot-idle" id="dot-reddit">●</span>
        </button>
        <button class="stop-btn" id="stop-reddit" onclick="stopScan('reddit')">⬛ Stop Reddit Scanner</button>

        <button class="scan-btn" id="btn-jobs" onclick="startScan('jobs')">
          <span style="font-size:15px">💼</span>
          <div class="btn-content">
            <div class="btn-name">Job Scanner</div>
            <div class="btn-meta">16 queries · ~3 min</div>
          </div>
          <span class="btn-dot dot-idle" id="dot-jobs">●</span>
        </button>
        <button class="stop-btn" id="stop-jobs" onclick="stopScan('jobs')">⬛ Stop Job Scanner</button>
      </div>

      <div class="log-wrap">
        <div class="log-head">Log</div>
        <div class="log-body" id="log">
          <p style="color:#444d56">Ready. Run a scanner above.</p>
        </div>
      </div>
    </div>

    <!-- Main -->
    <div class="main">

      <!-- Tabs -->
      <div class="tabs">
        <div class="tab active" id="tab-reddit" onclick="switchTab('reddit')">
          Reddit Signals <span class="tab-count" id="cnt-reddit">0</span>
        </div>
        <div class="tab" id="tab-jobs" onclick="switchTab('jobs')">
          Job Signals <span class="tab-count" id="cnt-jobs">0</span>
        </div>
      </div>

      <!-- Reddit Panel -->
      <div class="panel active" id="panel-reddit">
        <div class="toolbar">
          <select id="flt-reddit-type" onchange="applyFilters('reddit')">
            <option value="">All Signal Types</option>
            <option value="Evaluating / Implementing ERP">Evaluating / Implementing</option>
            <option value="NetSuite Support / Rescue Needed">Support / Rescue</option>
            <option value="ERP Migration Signal">ERP Migration</option>
            <option value="Unhappy with NetSuite Partner">Unhappy with Partner</option>
          </select>
          <input type="text" id="srch-reddit" placeholder="🔍  Search title, excerpt, author..."
                 oninput="applyFilters('reddit')">
          <div class="tb-spacer"></div>
          <span class="file-label" id="file-reddit"></span>
          <button class="export-btn" onclick="doExport('reddit')">↓ Export CSV</button>
        </div>
        <div class="tbl-wrap">
          <div id="empty-reddit" class="empty">
            <div class="empty-icon">📡</div>
            <div class="empty-title">No results yet</div>
            <div class="empty-sub">Click Reddit Scanner to start</div>
          </div>
          <div id="tbl-reddit" style="display:none;height:100%"></div>
        </div>
      </div>

      <!-- Jobs Panel -->
      <div class="panel" id="panel-jobs">
        <div class="toolbar">
          <select id="flt-jobs-type" onchange="applyFilters('jobs')">
            <option value="">All Signal Types</option>
            <option value="Evaluating / Implementing ERP">Evaluating / Implementing</option>
            <option value="NetSuite Support / Rescue Needed">Support / Rescue</option>
            <option value="ERP Migration Signal">ERP Migration</option>
          </select>
          <input type="text" id="srch-jobs" placeholder="🔍  Search company, title, decision maker..."
                 oninput="applyFilters('jobs')">
          <div class="tb-spacer"></div>
          <span class="file-label" id="file-jobs"></span>
          <button class="export-btn" onclick="doExport('jobs')">↓ Export CSV</button>
        </div>
        <div class="tbl-wrap">
          <div id="empty-jobs" class="empty">
            <div class="empty-icon">💼</div>
            <div class="empty-title">No results yet</div>
            <div class="empty-sub">Click Job Scanner to start</div>
          </div>
          <div id="tbl-jobs" style="display:none;height:100%"></div>
        </div>
      </div>

    </div><!-- /main -->
  </div><!-- /body -->
</div><!-- /app -->

<script>
// ─── Constants ────────────────────────────────────────────────────────────────
const SIGNAL_COLORS = {
  "Evaluating / Implementing ERP":   "#58a6ff",
  "NetSuite Support / Rescue Needed":"#f85149",
  "ERP Migration Signal":            "#d29922",
  "Unhappy with NetSuite Partner":   "#bc8cff",
};

// ─── Helpers ──────────────────────────────────────────────────────────────────
function badge(value) {
  const c = SIGNAL_COLORS[value] || "#8b949e";
  return `<span style="background:${c}22;color:${c};border:1px solid ${c}55;
    padding:2px 7px;border-radius:4px;font-size:10px;font-weight:600;
    white-space:nowrap">${value}</span>`;
}

function linkBtn(url, label) {
  if (!url) return '<span style="color:#444d56">—</span>';
  const safe = url.replace(/"/g, '&quot;');
  return `<a href="${safe}" target="_blank"
    style="color:#58a6ff;text-decoration:none;font-size:11px;
           border:1px solid #1f3558;padding:2px 8px;border-radius:4px;
           background:#1f3558;white-space:nowrap">${label}</a>`;
}

function titleLink(title, url) {
  if (!url) return title || '';
  const t = (title || '').replace(/"/g,'&quot;');
  return `<a href="${url}" target="_blank"
    style="color:#e6edf3;text-decoration:none" title="${t}">${title}</a>`;
}

// ─── Tables ───────────────────────────────────────────────────────────────────
const tables = {};

function initRedditTable() {
  tables.reddit = new Tabulator("#tbl-reddit", {
    height: "100%",
    layout: "fitColumns",
    pagination: "local",
    paginationSize: 50,
    paginationSizeSelector: [25, 50, 100, 200],
    initialSort: [{column: "relevance_score", dir: "desc"}],
    columns: [
      {
        title: "Score", field: "relevance_score", sorter: "number",
        width: 70, hozAlign: "center",
        formatter(cell) {
          const v = parseInt(cell.getValue()) || 0;
          const c = v >= 3 ? "#3fb950" : v === 2 ? "#d29922" : "#6e7681";
          return `<span style="color:${c};font-weight:700;font-size:15px">${v}</span>`;
        }
      },
      {
        title: "Signal", field: "signal_label", width: 195,
        formatter(cell) { return badge(cell.getValue()); }
      },
      {
        title: "Subreddit", field: "subreddit", width: 130,
        formatter(cell) {
          return `<span style="color:#8b949e">r/</span><span style="color:#58a6ff">${cell.getValue()}</span>`;
        }
      },
      {
        title: "Title", field: "title", minWidth: 230, widthGrow: 2,
        formatter(cell) {
          return titleLink(cell.getValue(), cell.getRow().getData().url);
        }
      },
      {
        title: "Excerpt", field: "body_excerpt", minWidth: 160, widthGrow: 2,
        formatter(cell) {
          const v = (cell.getValue() || "").substring(0, 160);
          return `<span style="color:#8b949e;font-size:11px">${v}${cell.getValue() && cell.getValue().length > 160 ? "…" : ""}</span>`;
        }
      },
      {
        title: "Author", field: "author", width: 125,
        formatter(cell) {
          const v = cell.getValue() || "";
          if (!v || v === "[deleted]") return `<span style="color:#444d56">[deleted]</span>`;
          return `<a href="https://reddit.com/u/${v}" target="_blank"
            style="color:#bc8cff;text-decoration:none">u/${v}</a>`;
        }
      },
      {
        title: "Date", field: "posted_date", sorter: "date",
        width: 95, hozAlign: "center",
        formatter(cell) { return `<span style="color:#8b949e">${cell.getValue()}</span>`; }
      },
      {
        title: "Link", field: "url", width: 75, hozAlign: "center",
        formatter(cell) { return linkBtn(cell.getValue(), "↗ Post"); }
      },
      {
        title: "▲", field: "upvotes", sorter: "number", width: 60, hozAlign: "center",
        formatter(cell) { return `<span style="color:#d29922">${cell.getValue()}</span>`; }
      },
      {
        title: "💬", field: "comments", sorter: "number", width: 55, hozAlign: "center",
        formatter(cell) { return `<span style="color:#8b949e">${cell.getValue()}</span>`; }
      },
    ]
  });
}

function initJobsTable() {
  tables.jobs = new Tabulator("#tbl-jobs", {
    height: "100%",
    layout: "fitColumns",
    pagination: "local",
    paginationSize: 50,
    paginationSizeSelector: [25, 50, 100, 200],
    columns: [
      {
        title: "Signal", field: "signal_label", width: 195,
        formatter(cell) { return badge(cell.getValue()); }
      },
      {
        title: "Company", field: "company", width: 160,
        formatter(cell) {
          return `<strong style="color:#e6edf3">${cell.getValue() || "—"}</strong>`;
        }
      },
      {
        title: "Job Title", field: "job_title", minWidth: 200, widthGrow: 2,
        formatter(cell) {
          return titleLink(cell.getValue(), cell.getRow().getData().job_url);
        }
      },
      {
        title: "Decision Maker", field: "decision_maker", width: 165,
        formatter(cell) {
          const v = cell.getValue() || "";
          if (!v) return '<span style="color:#444d56">—</span>';
          return `<span style="color:#3fb950;font-weight:500">${v}</span>`;
        }
      },
      {
        title: "DM Title", field: "dm_title", width: 165,
        formatter(cell) {
          return `<span style="color:#8b949e">${cell.getValue() || "—"}</span>`;
        }
      },
      {
        title: "LinkedIn", field: "dm_linkedin_url", width: 90, hozAlign: "center",
        formatter(cell) { return linkBtn(cell.getValue(), "↗ LI"); }
      },
      {
        title: "Website", field: "company_website", width: 90, hozAlign: "center",
        formatter(cell) { return linkBtn(cell.getValue(), "↗ Web"); }
      },
      {
        title: "Date", field: "scan_date", width: 95, hozAlign: "center",
        formatter(cell) { return `<span style="color:#8b949e">${cell.getValue() || "—"}</span>`; }
      },
      {
        title: "Link", field: "job_url", width: 75, hozAlign: "center",
        formatter(cell) { return linkBtn(cell.getValue(), "↗ Job"); }
      },
      {
        title: "Notes", field: "enrichment_notes", width: 200,
        formatter(cell) {
          const v = cell.getValue() || "";
          if (!v) return "";
          const c = v.toLowerCase().includes("manual") ? "#d29922" : "#8b949e";
          return `<span style="color:${c};font-size:11px">${v}</span>`;
        }
      },
    ]
  });
}

// ─── Tabs ─────────────────────────────────────────────────────────────────────
function switchTab(type) {
  document.querySelectorAll(".tab").forEach(t => t.classList.remove("active"));
  document.querySelectorAll(".panel").forEach(p => p.classList.remove("active"));
  document.getElementById(`tab-${type}`).classList.add("active");
  document.getElementById(`panel-${type}`).classList.add("active");
  if (tables[type]) setTimeout(() => tables[type].redraw(true), 10);
}

// ─── Filters ──────────────────────────────────────────────────────────────────
function applyFilters(type) {
  const t = tables[type];
  if (!t) return;
  const sigType   = document.getElementById(`flt-${type}-type`).value;
  const searchTxt = document.getElementById(`srch-${type}`).value.toLowerCase().trim();
  const textFields = type === "reddit"
    ? ["title", "body_excerpt", "author", "subreddit"]
    : ["company", "job_title", "decision_maker", "snippet", "company_website"];

  t.clearFilter();
  if (sigType) t.setFilter("signal_label", "=", sigType);
  if (searchTxt) {
    t.addFilter(data => textFields.some(f => (data[f] || "").toLowerCase().includes(searchTxt)));
  }
}

// ─── Scanner ──────────────────────────────────────────────────────────────────
function startScan(type) {
  const btn     = document.getElementById(`btn-${type}`);
  const dot     = document.getElementById(`dot-${type}`);
  const stopBtn = document.getElementById(`stop-${type}`);

  btn.disabled = true;
  btn.classList.add("running");
  stopBtn.style.display = "block";
  dot.className = "btn-dot dot-running pulsing";
  dot.textContent = "●";

  clearLog();
  log(`Starting ${type} scanner…`, "sep");

  const es = new EventSource(`/run/${type}`);

  es.onmessage = function(e) {
    const d = JSON.parse(e.data);
    if (d.done) {
      es.close();
      btn.disabled = false;
      btn.classList.remove("running");
      stopBtn.style.display = "none";
      if (d.code === 0) {
        dot.className = "btn-dot dot-done";
        log("✓ Complete — loading results…", "ok");
        loadResults(type);
      } else {
        dot.className = "btn-dot dot-error";
        dot.textContent = "✗";
        log("✗ Scanner exited with errors — see log above", "err");
      }
    } else if (d.line !== undefined) {
      const l = d.line;
      const cls = l.includes("error") || l.includes("Error") ? "err"
                : l.includes("Done") || l.startsWith("✓") ? "ok"
                : l.startsWith("===") || l.startsWith("[") ? "sep"
                : "";
      log(l, cls);
    }
  };

  es.onerror = function() {
    es.close();
    btn.disabled = false;
    btn.classList.remove("running");
    stopBtn.style.display = "none";
    dot.className = "btn-dot dot-error";
    log("Connection error", "err");
  };
}

async function stopScan(type) {
  const btn     = document.getElementById(`btn-${type}`);
  const dot     = document.getElementById(`dot-${type}`);
  const stopBtn = document.getElementById(`stop-${type}`);
  log(`Stopping ${type} scanner…`, "err");
  await fetch(`/stop/${type}`);
  btn.disabled = false;
  btn.classList.remove("running");
  stopBtn.style.display = "none";
  dot.className = "btn-dot dot-idle";
  dot.textContent = "●";
  log("Stopped.", "err");
}

// ─── Log ──────────────────────────────────────────────────────────────────────
function log(text, cls) {
  const el = document.getElementById("log");
  const p  = document.createElement("p");
  if (cls) p.className = `l-${cls}`;
  p.textContent = text;
  el.appendChild(p);
  el.scrollTop = el.scrollHeight;
}
function clearLog() {
  document.getElementById("log").innerHTML = "";
}

// ─── Load Results ─────────────────────────────────────────────────────────────
async function loadResults(type) {
  try {
    const res  = await fetch(`/results/${type}`);
    const data = await res.json();
    const rows = data.rows || [];

    document.getElementById(`cnt-${type}`).textContent  = rows.length;
    document.getElementById(`file-${type}`).textContent = data.file || "";

    const emptyEl = document.getElementById(`empty-${type}`);
    const tblEl   = document.getElementById(`tbl-${type}`);

    if (rows.length === 0) {
      emptyEl.style.display = "flex";
      tblEl.style.display   = "none";
      return;
    }

    emptyEl.style.display = "none";
    tblEl.style.display   = "block";

    if (!tables[type]) {
      if (type === "reddit") initRedditTable();
      else                   initJobsTable();
    }

    tables[type].setData(rows);
    setTimeout(() => { if (tables[type]) tables[type].redraw(true); }, 150);
    document.getElementById("last-updated").textContent =
      `Last loaded: ${new Date().toLocaleTimeString()}`;
    log(`Loaded ${rows.length} results from ${data.file}`, "ok");

  } catch(err) {
    log(`Failed to load results: ${err}`, "err");
  }
}

// ─── Export ───────────────────────────────────────────────────────────────────
function doExport(type) {
  window.open(`/export/${type}`, "_blank");
}

// ─── Init ─────────────────────────────────────────────────────────────────────
window.addEventListener("load", () => {
  loadResults("reddit");
  loadResults("jobs");
});
</script>
</body>
</html>
"""

# ─── Entry Point ──────────────────────────────────────────────────────────────
if __name__ == "__main__":
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    port = int(os.environ.get("PORT", 8080))
    host = "0.0.0.0"  # required for Railway / any cloud host
    print("\n  ╔══════════════════════════════════════╗")
    print("  ║  ERP Prospecting Signal Scanner      ║")
    print("  ╠══════════════════════════════════════╣")
    print(f"  ║  Running on port {port:<21}║")
    print("  ║  Stop:  Ctrl+C                        ║")
    print("  ╚══════════════════════════════════════╝\n")
    app.run(debug=False, host=host, port=port, threaded=True)
