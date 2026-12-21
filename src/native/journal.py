"""StudySync’s private journal and interruptible monotonic focus clock."""

import csv
import math
import sqlite3
import time
import uuid
from datetime import date, datetime, timedelta
from pathlib import Path


def stamp():
    return datetime.now().isoformat(timespec="seconds")


def safe_cell(cell):
    value = str(cell)
    return "'" + value if value.lstrip().startswith(("=", "+", "-", "@")) else value


class Journal:
    def __init__(self, filename):
        Path(filename).parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(filename)
        self.db.row_factory = sqlite3.Row
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS completed(
            token TEXT PRIMARY KEY,
            ended TEXT NOT NULL,
            label TEXT NOT NULL,
            minutes INTEGER NOT NULL CHECK(minutes BETWEEN 1 AND 180),
            note TEXT NOT NULL DEFAULT ''
        );
        CREATE TABLE IF NOT EXISTS plan(
            id INTEGER PRIMARY KEY, label TEXT NOT NULL,
            minutes INTEGER NOT NULL CHECK(minutes BETWEEN 1 AND 180),
            due TEXT NOT NULL, finished INTEGER NOT NULL DEFAULT 0 CHECK(finished IN (0,1))
        );
        CREATE TABLE IF NOT EXISTS active(
            singleton INTEGER PRIMARY KEY CHECK(singleton=1),
            token TEXT NOT NULL,label TEXT NOT NULL,
            minutes INTEGER NOT NULL,
            remaining REAL NOT NULL,
            task INTEGER, rest INTEGER NOT NULL
        );
        CREATE TABLE IF NOT EXISTS preferences(
            name TEXT PRIMARY KEY,value TEXT NOT NULL
        );
        """)

    def close(self):
        self.db.close()

    def setting(self, key, default):
        value = self.db.execute(
            "SELECT value FROM preferences WHERE name=?", (key,)
        ).fetchone()
        return value[0] if value else default

    def change(self, key, value):
        with self.db:
            self.db.execute(
                "INSERT OR REPLACE INTO preferences VALUES(?,?)", (key, str(value))
            )

    def add(self, label, minutes, due):
        if not label.strip() or len(label) > 120:
            raise ValueError("Enter a study goal of 1–120 characters.")
        with self.db:
            return self.db.execute(
                "INSERT INTO plan(label,minutes,due) VALUES(?,?,?)",
                (label.strip(), minutes, date.fromisoformat(due).isoformat()),
            ).lastrowid

    def toggle(self, key):
        with self.db:
            self.db.execute("UPDATE plan SET finished=1-finished WHERE id=?", (key,))

    def annotate(self, token, note):
        with self.db:
            self.db.execute(
                "UPDATE completed SET note=? WHERE token=?", (note[:800], token)
            )

    def plans(self):
        return list(self.db.execute("SELECT * FROM plan ORDER BY finished,due,id"))

    def history(self):
        return list(
            self.db.execute("SELECT * FROM completed ORDER BY ended DESC,rowid DESC")
        )

    def weekly(self, today=None):
        today = today or date.today()
        start = today - timedelta(days=6)
        rows = self.db.execute(
            "SELECT substr(ended,1,10) AS day,sum(minutes) FROM completed WHERE ended>=? GROUP BY day",
            (start.isoformat(),),
        )
        summary = dict(rows)
        return [
            (d.strftime("%a"), summary.get(d.isoformat(), 0))
            for d in (start + timedelta(days=n) for n in range(7))
        ]

    def export(self, path):
        with open(path, "w", newline="", encoding="utf-8-sig") as file:
            writer = csv.writer(file)
            writer.writerow(
                ["Finished (local time)", "Intention", "Minutes", "Reflection"]
            )
            for row in reversed(self.history()):
                writer.writerow(
                    [
                        row["ended"],
                        safe_cell(row["label"]),
                        row["minutes"],
                        safe_cell(row["note"]),
                    ]
                )


class Session:
    def __init__(self, journal, clock=time.monotonic):
        self.journal = journal
        self.clock = clock
        self.item = None
        self.deadline = None
        row = journal.db.execute("SELECT * FROM active WHERE singleton=1").fetchone()
        if row:
            self.item = dict(row)

    @property
    def running(self):
        return self.deadline is not None

    @property
    def remaining(self):
        if not self.item:
            return 0
        return (
            max(0, self.deadline - self.clock())
            if self.running
            else self.item["remaining"]
        )

    def start(self, label, minutes, task=None, rest=False):
        if self.item:
            raise ValueError("Finish or reset the current session first.")
        if type(minutes) is not int or not 1 <= minutes <= 180:
            raise ValueError("Choose 1–180 minutes.")
        label = "Break" if rest else label.strip() or "Independent study"
        token = uuid.uuid4().hex
        with self.journal.db as db:
            db.execute(
                "INSERT INTO active VALUES(1,?,?,?,?,?,?)",
                (token, label[:120], minutes, minutes * 60, task, int(rest)),
            )
        self.item = dict(
            db.execute("SELECT * FROM active WHERE singleton=1").fetchone()
        )
        self.resume()

    def checkpoint(self):
        if not self.item:
            return
        remaining = self.remaining
        with self.journal.db as db:
            db.execute(
                "UPDATE active SET remaining=? WHERE token=?",
                (remaining, self.item["token"]),
            )
        self.item["remaining"] = remaining

    def pause(self):
        if self.running:
            self.checkpoint()
            self.deadline = None

    def resume(self):
        if self.item and not self.running:
            self.deadline = self.clock() + self.item["remaining"]

    def reset(self):
        if not self.item:
            return
        with self.journal.db as db:
            db.execute("DELETE FROM active WHERE token=?", (self.item["token"],))
        self.item = self.deadline = None

    def finish_if_due(self):
        if not self.item or not self.running or self.remaining > 0:
            return None
        item = self.item
        with self.journal.db as db:
            changed = db.execute(
                "DELETE FROM active WHERE token=?", (item["token"],)
            ).rowcount
            if changed and not item["rest"]:
                db.execute(
                    "INSERT INTO completed(token,ended,label,minutes) VALUES(?,?,?,?)",
                    (item["token"], stamp(), item["label"], item["minutes"]),
                )
                db.execute("UPDATE plan SET finished=1 WHERE id=?", (item["task"],))
        self.item = self.deadline = None
        return item if changed else None


def display_time(seconds):
    seconds = max(0, math.ceil(seconds))
    return f"{seconds // 60:02}:{seconds % 60:02}"
