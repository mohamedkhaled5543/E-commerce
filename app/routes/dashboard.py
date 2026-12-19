"""
app/routes/dashboard.py
─────────────────────────────────────────────────────────────────────────────
Custom monitoring dashboard endpoints (no Grafana/ELK required).

  GET /api/v1/dashboard/health        → DB + Redis health check
  GET /api/v1/dashboard/metrics       → API request stats per endpoint
  GET /api/v1/dashboard/logs          → recent application logs
  GET /api/v1/dashboard/              → HTML dashboard UI [Admin only]
─────────────────────────────────────────────────────────────────────────────
Member responsibility: Member 4 (testing-dashboard branch)
"""

from pathlib import Path

from fastapi import APIRouter, Depends, Query
from fastapi.responses import HTMLResponse
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.dependencies import require_admin
from app.core.logging import LOG_BUFFER, REQUEST_METRICS
from app.database import get_db, engine
from app.models.user import User
from app.services.cache import check_redis_health

router = APIRouter(prefix="/dashboard", tags=["Monitoring Dashboard"])


# ─── JSON API endpoints ───────────────────────────────────────────────────────

@router.get("/health", summary="System health check [Admin]")
def health_check(
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Returns health status for the API, PostgreSQL, and Redis."""
    # Database ping
    try:
        db.execute(text("SELECT 1"))
        db_status = {"status": "healthy"}
    except Exception as exc:
        db_status = {"status": "unhealthy", "error": str(exc)}

    redis_status = check_redis_health()

    overall = (
        "healthy"
        if db_status["status"] == "healthy" and redis_status["status"] == "healthy"
        else "degraded"
    )

    return {
        "overall": overall,
        "services": {
            "api": {"status": "healthy"},
            "database": db_status,
            "redis": redis_status,
        },
    }


@router.get("/metrics", summary="API request metrics [Admin]")
def get_metrics(_admin: User = Depends(require_admin)):
    """
    Returns per-endpoint stats:
    - total_requests
    - total_errors
    - avg_response_time_ms
    - last_status_code
    """
    metrics = list(REQUEST_METRICS.values())
    metrics.sort(key=lambda x: x["total_requests"], reverse=True)

    total_requests = sum(m["total_requests"] for m in metrics)
    total_errors = sum(m["total_errors"] for m in metrics)
    error_rate = round(total_errors / total_requests * 100, 2) if total_requests else 0

    return {
        "summary": {
            "total_requests": total_requests,
            "total_errors": total_errors,
            "error_rate_percent": error_rate,
        },
        "endpoints": metrics,
    }


@router.get("/logs", summary="Recent application logs [Admin]")
def get_logs(
    limit: int = Query(default=100, ge=1, le=500),
    level: str | None = None,
    _admin: User = Depends(require_admin),
):
    """
    Returns the most recent log entries from the in-memory buffer.

    - **limit**: max number of entries to return (default 100, max 500)
    - **level**: optional filter by log level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
    """
    logs = list(LOG_BUFFER)

    if level:
        logs = [log for log in logs if log["level"] == level.upper()]

    # Return newest first, up to `limit`
    return {
        "total": len(logs),
        "logs": list(reversed(logs))[:min(limit, 500)],
    }


# ─── HTML Dashboard UI ────────────────────────────────────────────────────────

@router.get("/", response_class=HTMLResponse, summary="Monitoring Dashboard UI [Admin]")
def dashboard_ui(token: str | None = None):
    """
    Interactive HTML dashboard.
    Auto-refreshes every 10 seconds and displays:
      - System health status
      - Request counts and response times per endpoint
      - Error rate
      - Recent log stream (colour-coded by level)
    """
    return HTMLResponse(content=_DASHBOARD_HTML)


_DASHBOARD_HTML = """
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>E-Commerce API Dashboard</title>
  <style>
    * { box-sizing: border-box; margin: 0; padding: 0; }
    body { font-family: 'Segoe UI', Arial, sans-serif; background: #0f172a; color: #e2e8f0; min-height: 100vh; }
    header { background: #1e293b; padding: 1rem 2rem; display: flex; align-items: center; justify-content: space-between; border-bottom: 1px solid #334155; }
    header h1 { font-size: 1.4rem; color: #38bdf8; }
    #refresh-info { font-size: 0.8rem; color: #64748b; }
    main { padding: 1.5rem 2rem; display: grid; gap: 1.5rem; }
    .card { background: #1e293b; border-radius: 10px; padding: 1.25rem; border: 1px solid #334155; }
    .card h2 { font-size: 1rem; color: #94a3b8; text-transform: uppercase; letter-spacing: 0.05em; margin-bottom: 1rem; }
    .health-grid { display: flex; gap: 1rem; flex-wrap: wrap; }
    .health-item { background: #0f172a; border-radius: 8px; padding: 0.75rem 1.25rem; flex: 1; min-width: 140px; }
    .health-item .label { font-size: 0.75rem; color: #64748b; margin-bottom: 0.25rem; }
    .health-item .val { font-size: 1.1rem; font-weight: 600; }
    .healthy { color: #4ade80; }
    .unhealthy, .degraded { color: #f87171; }
    .stats-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(160px, 1fr)); gap: 1rem; }
    .stat-box { background: #0f172a; border-radius: 8px; padding: 1rem; text-align: center; }
    .stat-box .num { font-size: 2rem; font-weight: 700; color: #38bdf8; }
    .stat-box .lbl { font-size: 0.75rem; color: #94a3b8; margin-top: 0.25rem; }
    table { width: 100%; border-collapse: collapse; font-size: 0.875rem; }
    th { text-align: left; padding: 0.5rem 0.75rem; color: #64748b; font-weight: 500; border-bottom: 1px solid #334155; }
    td { padding: 0.5rem 0.75rem; border-bottom: 1px solid #1e293b; }
    tr:hover td { background: #0f172a; }
    .log-stream { max-height: 320px; overflow-y: auto; font-family: monospace; font-size: 0.8rem; }
    .log-row { display: flex; gap: 0.75rem; padding: 0.3rem 0.5rem; border-radius: 4px; line-height: 1.4; }
    .log-row:hover { background: #0f172a; }
    .log-time { color: #475569; white-space: nowrap; }
    .log-level { width: 56px; font-weight: 700; text-align: center; border-radius: 3px; padding: 0 4px; }
    .level-DEBUG { color: #94a3b8; }
    .level-INFO  { color: #38bdf8; }
    .level-WARNING { color: #fbbf24; }
    .level-ERROR { color: #f87171; }
    .level-CRITICAL { color: #ef4444; background: #450a0a; }
    .log-msg { color: #cbd5e1; flex: 1; word-break: break-all; }
    .error-row td { color: #f87171; }
    .badge { display: inline-block; padding: 2px 8px; border-radius: 12px; font-size: 0.75rem; background: #334155; }
  </style>
</head>
<body>
  <header>
    <h1>🛒 E-Commerce API &mdash; Monitoring Dashboard</h1>
    <span id="refresh-info">Auto-refresh in <span id="countdown">10</span>s</span>
  </header>
  <main>
    <!-- Health -->
    <div class="card" id="health-card">
      <h2>System Health</h2>
      <div class="health-grid" id="health-grid">Loading...</div>
    </div>

    <!-- Summary Stats -->
    <div class="card">
      <h2>Request Summary</h2>
      <div class="stats-grid" id="stats-grid">Loading...</div>
    </div>

    <!-- Endpoints Table -->
    <div class="card">
      <h2>Endpoint Metrics</h2>
      <table id="endpoints-table">
        <thead><tr>
          <th>Endpoint</th><th>Requests</th><th>Errors</th><th>Avg Response (ms)</th><th>Last Status</th>
        </tr></thead>
        <tbody id="endpoints-body"><tr><td colspan="5">Loading...</td></tr></tbody>
      </table>
    </div>

    <!-- Logs -->
    <div class="card">
      <h2>Recent Logs</h2>
      <div class="log-stream" id="log-stream">Loading...</div>
    </div>
  </main>

  <script>
    const BASE = '/api/v1';
    const urlToken = new URLSearchParams(window.location.search).get("token");
    if (urlToken) localStorage.setItem("dashboard_token", urlToken);
    const TOKEN = urlToken || localStorage.getItem('dashboard_token') || (() => {
      const t = prompt('Enter your Admin JWT token for the dashboard:');
      if (t) localStorage.setItem('dashboard_token', t);
      return t;
    })();

    async function apiFetch(path) {
      const res = await fetch(BASE + path, {
        headers: { Authorization: 'Bearer ' + TOKEN }
      });
      if (!res.ok) throw new Error(await res.text());
      return res.json();
    }

    function statusClass(s) {
      if (!s) return '';
      return s === 'healthy' ? 'healthy' : (s === 'degraded' ? 'degraded' : 'unhealthy');
    }

    async function loadHealth() {
      try {
        const data = await apiFetch('/dashboard/health');
        const grid = document.getElementById('health-grid');
        const services = data.services;
        grid.innerHTML = Object.entries(services).map(([name, info]) => `
          <div class="health-item">
            <div class="label">${name.toUpperCase()}</div>
            <div class="val ${statusClass(info.status)}">${info.status.toUpperCase()}</div>
            ${info.used_memory_human ? `<div style="font-size:0.75rem;color:#64748b">Mem: ${info.used_memory_human}</div>` : ''}
          </div>
        `).join('');
      } catch(e) { document.getElementById('health-grid').innerHTML = '<span style="color:#f87171">Failed to load health data</span>'; }
    }

    async function loadMetrics() {
      try {
        const data = await apiFetch('/dashboard/metrics');
        const s = data.summary;
        document.getElementById('stats-grid').innerHTML = `
          <div class="stat-box"><div class="num">${s.total_requests}</div><div class="lbl">Total Requests</div></div>
          <div class="stat-box"><div class="num" style="color:#f87171">${s.total_errors}</div><div class="lbl">Total Errors</div></div>
          <div class="stat-box"><div class="num" style="color:${s.error_rate_percent > 5 ? '#f87171':'#4ade80'}">${s.error_rate_percent}%</div><div class="lbl">Error Rate</div></div>
        `;
        const tbody = document.getElementById('endpoints-body');
        if (!data.endpoints.length) { tbody.innerHTML = '<tr><td colspan="5" style="color:#64748b">No requests recorded yet.</td></tr>'; return; }
        tbody.innerHTML = data.endpoints.map(ep => `
          <tr class="${ep.total_errors > 0 && ep.total_errors === ep.total_requests ? 'error-row' : ''}">
            <td><span class="badge">${ep.method}</span> ${ep.endpoint}</td>
            <td>${ep.total_requests}</td>
            <td>${ep.total_errors}</td>
            <td>${ep.avg_response_time_ms.toFixed(1)}</td>
            <td><span style="color:${ep.last_status_code < 400 ? '#4ade80':'#f87171'}">${ep.last_status_code}</span></td>
          </tr>
        `).join('');
      } catch(e) { document.getElementById('stats-grid').innerHTML = '<span style="color:#f87171">Failed to load metrics</span>'; }
    }

    async function loadLogs() {
      try {
        const data = await apiFetch('/dashboard/logs?limit=80');
        const stream = document.getElementById('log-stream');
        if (!data.logs.length) { stream.innerHTML = '<span style="color:#64748b">No logs yet.</span>'; return; }
        stream.innerHTML = data.logs.map(log => `
          <div class="log-row">
            <span class="log-time">${log.time}</span>
            <span class="log-level level-${log.level}">${log.level}</span>
            <span class="log-msg">${log.message}</span>
          </div>
        `).join('');
      } catch(e) { document.getElementById('log-stream').innerHTML = '<span style="color:#f87171">Failed to load logs</span>'; }
    }

    async function refresh() { await Promise.all([loadHealth(), loadMetrics(), loadLogs()]); }

    let count = 10;
    function tick() {
      count--;
      document.getElementById('countdown').textContent = count;
      if (count <= 0) { count = 10; refresh(); }
    }
    setInterval(tick, 1000);
    refresh();
  </script>
</body>
</html>
"""