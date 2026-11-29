"""Penyimpanan SQLite lintas platform."""
import os
import sqlite3
from pathlib import Path
from datetime import datetime, timezone

def _data_dir():
    configured = os.environ.get("DJM_DATA_DIR")
    if configured:
        return Path(configured).expanduser()
    if os.environ.get("ANDROID_ARGUMENT"):
        try:
            from kivy.app import App
            app = App.get_running_app()
            if app:
                return Path(app.user_data_dir)
        except Exception:
            pass
    base = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local" / "share"))
    return base / "djm-tools"

DB_PATH = _data_dir() / "djm-tools.sqlite3"

def connect():
    global DB_PATH
    # Resolusi ulang saat runtime: pada Android, App.user_data_dir baru
    # tersedia setelah instance Kivy berjalan.
    DB_PATH = _data_dir() / "djm-tools.sqlite3"
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(str(DB_PATH))
    con.row_factory = sqlite3.Row
    con.execute("""CREATE TABLE IF NOT EXISTS scans (
        id INTEGER PRIMARY KEY AUTOINCREMENT, target TEXT NOT NULL, mode TEXT NOT NULL,
        started_at TEXT NOT NULL, finished_at TEXT NOT NULL, total INTEGER NOT NULL,
        high INTEGER NOT NULL, medium INTEGER NOT NULL, low INTEGER NOT NULL,
        info INTEGER NOT NULL, report_json TEXT NOT NULL)""")
    con.execute("""CREATE TABLE IF NOT EXISTS projects (
        id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, target TEXT NOT NULL,
        authorization_note TEXT DEFAULT '', created_at TEXT NOT NULL)""")
    con.commit()
    return con

def save_scan(report):
    import json
    con=connect(); s=report["summary"]
    cur=con.execute("""INSERT INTO scans(target,mode,started_at,finished_at,total,high,medium,low,info,report_json)
        VALUES(?,?,?,?,?,?,?,?,?,?)""",
        (report["target"],report["mode"],report["started_at"],report["finished_at"],
         s["total"],s["high"],s["medium"],s["low"],s["info"],json.dumps(report)))
    con.commit(); scan_id=cur.lastrowid; con.close(); return scan_id

def recent_scans(limit=30):
    con=connect()
    rows=con.execute("SELECT id,target,mode,started_at,finished_at,total,high,medium,low,info FROM scans ORDER BY id DESC LIMIT ?",(limit,)).fetchall()
    con.close(); return [dict(x) for x in rows]

def get_scan(scan_id):
    import json
    con=connect(); row=con.execute("SELECT report_json FROM scans WHERE id=?",(scan_id,)).fetchone()
    con.close(); return json.loads(row["report_json"]) if row else None

def create_project(name,target,note=""):
    con=connect()
    cur=con.execute("INSERT INTO projects(name,target,authorization_note,created_at) VALUES(?,?,?,?)",
                    (name,target,note,datetime.now(timezone.utc).isoformat()))
    con.commit(); i=cur.lastrowid; con.close(); return i

def projects():
    con=connect(); rows=con.execute("SELECT * FROM projects ORDER BY id DESC").fetchall()
    con.close(); return [dict(x) for x in rows]
