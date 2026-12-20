"""Review an explicit, non-recursive plan before touching any study materials."""

import json
import os
from pathlib import Path
import secrets
from threading import Lock

from scanner import DocumentScanner


def identity(path):
    info = path.lstat()
    return info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns


def confined(root, path):
    # Reject links even if they point to another folder under the same root.
    if not path.is_relative_to(root):
        return False
    current = root
    for part in path.relative_to(root).parts:
        if part in ("..", ".") or ":" in part:
            return False
        current /= part
        if current.is_symlink() or getattr(current, "is_junction", lambda: False)():
            return False
    return current.resolve() == current


def transfer(root, source, target, expected):
    """Exclusive target creation. Leave the source intact on unsupported filesystems."""
    if (
        not confined(root, source)
        or not confined(root, target)
        or not source.is_file()
        or identity(source) != expected
    ):
        raise OSError("Changed file or destination")
    target.parent.mkdir(parents=True, exist_ok=True)
    if not confined(root, target):
        raise OSError("Changed parent")
    os.link(source, target)
    if identity(target) != expected or identity(source) != expected:
        raise OSError("Changed file")
    source.unlink()


class FilingDesk:
    def __init__(self):
        self.lock = Lock()
        self.scanner = DocumentScanner()
        cfg = json.loads(
            Path(__file__).with_name("config.json").read_text(encoding="utf8")
        )
        self.rules = cfg["taxonomy"]
        self.ticket = None
        self.plan = {}
        self.history = []
        self.root = None

    def suggest(self, path, scan):
        match = self.scanner._analyze_text(path.stem.lower())
        method = "Filename"
        if not match and scan and path.stat().st_size <= 15 * 1024 * 1024:
            if path.suffix.lower() == ".pdf":
                match, method = self.scanner.scan_pdf(path), "PDF text"
            if path.suffix.lower() in (".png", ".jpg", ".jpeg"):
                match, method = self.scanner.scan_image(path), "OCR"
        if match in self.rules:
            return match, method
        choices = [
            label
            for label, extensions in self.rules.items()
            if path.suffix.lower().lstrip(".")
            in [ext.lower().lstrip(".") for ext in extensions]
        ]
        # Multiple subjects accept PDFs. Do not choose one arbitrarily.
        if len(choices) == 1 and path.suffix.lower() not in (".png", ".jpg", ".jpeg"):
            return choices[0], "File type"
        return "", "Choose folder"

    def review(self, body):
        raw = body["folder"].strip()
        if not raw or not Path(raw).expanduser().is_absolute():
            return {"error": "Enter the full path of a study folder."}
        root = Path(raw).expanduser().resolve(strict=True)
        if not root.is_dir() or root == root.parent:
            return {"error": "Choose a study folder inside a drive."}
        plan, rows = {}, []
        for path in sorted(root.iterdir(), key=lambda p: p.name.lower()):
            if (
                path.name.startswith(".")
                or not confined(root, path)
                or not path.is_file()
            ):
                continue
            if len(rows) == 200:
                return {"error": "Choose a folder with at most 200 visible files."}
            signature = identity(path)
            category, method = self.suggest(path, body.get("deep") is True)
            plan[path.name] = signature
            rows.append({"name": path.name, "category": category, "method": method})
        self.root, self.plan, self.ticket = root, plan, secrets.token_hex(16)
        return {"ticket": self.ticket, "rows": rows, "folders": list(self.rules)}

    def apply(self, body):
        if not self.ticket or self.ticket != body["ticket"]:
            return {"error": "Preview expired. Review this folder again."}
        moves = body["moves"]
        if not isinstance(moves, list) or not 0 < len(moves) <= 200:
            raise ValueError()
        targets = {}
        for entry in moves:
            name, category = entry["name"], entry["category"]
            if name not in self.plan or name in targets or category not in self.rules:
                raise ValueError()
            target = self.root / category / name
            if not confined(self.root, target) or target == self.root / name:
                raise ValueError()
            targets[name] = target
        self.ticket = None
        log, skipped = [], []
        for name, target in targets.items():
            path = self.root / name
            try:
                transfer(self.root, path, target, self.plan[name])
                log.append((self.root, target, path, self.plan[name]))
            except OSError:
                skipped.append(name)
        if log:
            self.history = log
        return {"count": len(log), "skipped": skipped, "undo": len(self.history)}

    def undo(self):
        remaining = []
        for entry in self.history:
            try:
                transfer(*entry)
            except OSError:
                remaining.append(entry)
        count = len(self.history) - len(remaining)
        self.history = remaining
        return {
            "count": count,
            "skipped": [item[1].name for item in remaining],
            "undo": len(remaining),
        }

    def dispatch(self, body):
        with self.lock:
            action = body["action"]
            if action == "preview":
                return self.review(body)
            if action == "apply":
                return self.apply(body)
            if action == "undo":
                return self.undo()
            if action == "state":
                return {"undo": len(self.history), "folders": list(self.rules)}
            raise ValueError()
