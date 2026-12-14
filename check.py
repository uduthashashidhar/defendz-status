"""Checks Defendz from outside AWS and writes the status page's data (run by GitHub every 5 minutes).

Only the Python standard library. Reads three public things:
  1. the client portal opens            (CONSOLE_URL/client)
  2. the agent door answers              (AGENT_HOST:AGENT_PORT, TCP only, nothing is sent)
  3. the platform's own view of its parts (CONSOLE_URL/api/v1/health/status, which names no client)
Writes data/status.json (now) and data/history.json (checks per day, IST, last 90 days).
"""
import json
import os
import socket
import time
import urllib.request
from datetime import datetime, timedelta, timezone

CONSOLE_URL = os.environ.get("CONSOLE_URL", "https://console.defendzsoc.com").rstrip("/")
AGENT_HOST = os.environ.get("AGENT_HOST", "agent.defendzsoc.com")
AGENT_PORT = int(os.environ.get("AGENT_PORT", "1514"))
HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data")
IST = timezone(timedelta(hours=5, minutes=30))
PARTS = ["monitoring", "portal", "alerts", "reports", "intel"]
KEEP_DAYS = 90
UA = {"User-Agent": "defendz-status-check/1"}


def _get(url, timeout=15):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as res:
        return res.status, res.read(200_000)


def portal_ok():
    try:
        code, _ = _get(f"{CONSOLE_URL}/client")
        return 200 <= code < 400
    except Exception:
        return False


def agent_door_ok():
    try:
        with socket.create_connection((AGENT_HOST, AGENT_PORT), timeout=8):
            return True
    except OSError:
        return False


def platform_view():
    try:
        code, body = _get(f"{CONSOLE_URL}/api/v1/health/status")
        return json.loads(body).get("parts") if code == 200 else None
    except Exception:
        return None


def now_status():
    view = platform_view()
    door = agent_door_ok()
    parts = {"portal": {"state": "running", "note": ""} if portal_ok() else
             {"state": "down", "note": "The client portal does not open right now. Monitoring and alerts may still work."}}
    if view is None:
        gone = {"state": "down", "note": "The platform does not answer right now."}
        for p in ("monitoring", "alerts", "reports", "intel"):
            parts[p] = dict(gone)
    else:
        for p in ("monitoring", "alerts", "reports", "intel"):
            v = view.get(p) or {}
            parts[p] = {"state": v.get("state", "down"), "note": v.get("note", "")}
    if not door:
        parts["monitoring"] = {"state": "down", "note": "Computers cannot send their logs right now. They keep them and send them when this is fixed."}
    return {"checked_at": int(time.time()), "parts": parts}


def _load(path, default):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def _save(path, data):
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=1, sort_keys=True)
        f.write("\n")
    os.replace(tmp, path)


def record(history, status):
    """One check per part per run. "Not connected yet" is not counted either way."""
    day = datetime.fromtimestamp(status["checked_at"], IST).strftime("%Y-%m-%d")
    days = history.setdefault("days", {})
    today = days.setdefault(day, {})
    for p in PARTS:
        state = status["parts"][p]["state"]
        if state == "not_connected":
            continue
        ok, total = today.get(p, [0, 0])
        today[p] = [ok + (1 if state == "running" else 0), total + 1]
    cutoff = (datetime.fromtimestamp(status["checked_at"], IST) - timedelta(days=KEEP_DAYS)).strftime("%Y-%m-%d")
    for d in [d for d in days if d < cutoff]:
        del days[d]
    return history


def main():
    os.makedirs(DATA, exist_ok=True)
    status = now_status()
    _save(os.path.join(DATA, "status.json"), status)
    hist_path = os.path.join(DATA, "history.json")
    _save(hist_path, record(_load(hist_path, {"days": {}}), status))
    print(json.dumps({p: status["parts"][p]["state"] for p in PARTS}))


if __name__ == "__main__":
    main()
