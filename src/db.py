"""SQLite storage for scan history."""
import json
import sqlite3

import config

SCHEMA = """
CREATE TABLE IF NOT EXISTS scans (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime')),
    original_file TEXT NOT NULL,
    overlay_file TEXT,
    mask_file TEXT,
    predicted TEXT NOT NULL,
    confidence REAL NOT NULL,
    severity TEXT NOT NULL,
    affected_percent REAL NOT NULL,
    low_confidence INTEGER NOT NULL DEFAULT 0,
    prediction_json TEXT NOT NULL,
    analysis_json TEXT NOT NULL
);
"""


def connect():
    config.DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(config.DB_PATH)
    con.row_factory = sqlite3.Row
    return con


def init_db():
    with connect() as con:
        con.executescript(SCHEMA)


def add_scan(original, overlay, mask, prediction, analysis) -> int:
    with connect() as con:
        cur = con.execute(
            "INSERT INTO scans (original_file, overlay_file, mask_file, predicted, confidence, severity,"
            " affected_percent, low_confidence, prediction_json, analysis_json) VALUES (?,?,?,?,?,?,?,?,?,?)",
            (original, overlay, mask, prediction["label"], prediction["confidence"], analysis["severity"],
             analysis["affected_percent"], int(prediction["low_confidence"]),
             json.dumps(prediction), json.dumps(analysis)))
        return cur.lastrowid


def get_scan(scan_id: int):
    with connect() as con:
        row = con.execute("SELECT * FROM scans WHERE id = ?", (scan_id,)).fetchone()
    if row is None:
        return None
    d = dict(row)
    d["prediction"], d["analysis"] = json.loads(d.pop("prediction_json")), json.loads(d.pop("analysis_json"))
    return d


def list_scans(limit=None, label=None, severity=None):
    sql, args = "SELECT * FROM scans WHERE 1=1", []
    if label:
        sql += " AND predicted = ?"; args.append(label)
    if severity:
        sql += " AND severity = ?"; args.append(severity)
    sql += " ORDER BY id DESC" + (f" LIMIT {int(limit)}" if limit else "")
    with connect() as con:
        return [dict(r) for r in con.execute(sql, args).fetchall()]


def delete_scan(scan_id: int):
    with connect() as con:
        row = con.execute("SELECT original_file, overlay_file, mask_file FROM scans WHERE id = ?", (scan_id,)).fetchone()
        con.execute("DELETE FROM scans WHERE id = ?", (scan_id,))
    return dict(row) if row else None


def clear_all():
    with connect() as con:
        rows = con.execute("SELECT original_file, overlay_file, mask_file FROM scans").fetchall()
        con.execute("DELETE FROM scans")
    return [dict(r) for r in rows]


def dashboard_stats() -> dict:
    with connect() as con:
        total = con.execute("SELECT COUNT(*) FROM scans").fetchone()[0]
        healthy = con.execute("SELECT COUNT(*) FROM scans WHERE predicted = 'Healthy'").fetchone()[0]
        avg_conf = con.execute("SELECT AVG(confidence) FROM scans").fetchone()[0]
        by_class = con.execute("SELECT predicted, COUNT(*) c FROM scans GROUP BY predicted ORDER BY c DESC").fetchall()
        by_sev = con.execute("SELECT severity, COUNT(*) c FROM scans GROUP BY severity").fetchall()
        per_day = con.execute(
            "SELECT date(created_at) d, COUNT(*) c FROM scans WHERE date(created_at) >= date('now', 'localtime', '-6 days') GROUP BY d").fetchall()
        days = [r[0] for r in con.execute(
            "WITH RECURSIVE n(i) AS (SELECT 0 UNION ALL SELECT i + 1 FROM n WHERE i < 6) "
            "SELECT date('now', 'localtime', '-' || (6 - i) || ' days') FROM n").fetchall()]
    counts = {r[0]: r[1] for r in per_day}
    return {
        "total": total, "healthy": healthy, "diseased": total - healthy,
        "avg_confidence": round(avg_conf, 1) if avg_conf else 0,
        "by_class": [{"label": r[0], "count": r[1]} for r in by_class],
        "by_severity": {r[0]: r[1] for r in by_sev},
        "per_day": [{"day": d, "count": counts.get(d, 0)} for d in days],
    }
