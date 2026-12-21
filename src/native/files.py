"""Review first, then explicitly confirm the selected moves. Never run a watcher."""

from pathlib import Path
from threading import Thread

from PySide6.QtCore import QObject, Signal
from PySide6.QtWidgets import (
    QAbstractItemView,
    QCheckBox,
    QFileDialog,
    QHeaderView,
    QMessageBox,
    QTableWidget,
    QTableWidgetItem,
)

from filing import FilingDesk

from .theme import MUTED, btn, combo, eyebrow, field, fill, panel, row, text, title


class Files(QObject):
    ready = Signal(object)

    def __init__(self, window):
        super().__init__(window)
        self.window = window
        self.service = FilingDesk()
        self.busy = False
        self.root = ""
        self.deep = False
        self.preview = None
        self.selection = {}
        self.result = "Choose a folder. No files move during review."
        self.ready.connect(self.finished)

    def show(self):
        root = self.window.content
        fill(
            root,
            row(
                title("File desk", 43),
                None,
                btn("Undo last batch", self.undo, key="undo"),
            ),
        )
        self.folder = field("Full path to your study folder", 4096)
        self.folder.setText(self.root)
        self.folder.textChanged.connect(self.change)
        self.scan = QCheckBox("Read trusted PDFs and images when filenames are unclear")
        self.scan.setChecked(self.deep)
        self.scan.toggled.connect(self.deep_change)
        self.review_button = btn("Review folder", self.preview_files, "gold")
        self.browse = btn("Browse…", self.choose)
        self.note = text(self.result, 14, wrap=True)
        self.header = fill(
            panel(),
            eyebrow("Local preview   /   Up to 200 files"),
            row((self.folder, 1), self.browse, self.review_button),
            self.scan,
            text(
                "Only top-level files are considered. Optional text extraction uses up to three PDF pages and local Tesseract OCR. Folder paths and contents stay on this computer.",
                13,
                MUTED,
                wrap=True,
            ),
            self.note,
        )
        fill(root, self.header)
        self.grid = QTableWidget(0, 3)
        self.grid.setMinimumHeight(245)
        self.grid.setHorizontalHeaderLabels(["Filename", "Suggested by", "Destination"])
        self.grid.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.grid.setSelectionMode(QAbstractItemView.SelectionMode.NoSelection)
        self.grid.setShowGrid(False)
        self.grid.setAlternatingRowColors(True)
        self.grid.setStyleSheet(
            "QTableWidget{background:#162922; alternate-background-color:#1a2f29;border:1px solid #394f43;border-radius:8px;} QHeaderView::section{background:#263d34;color:#eed29d;padding:10px;border:0px;text-align:left;}"
        )
        self.grid.verticalHeader().setVisible(False)
        self.grid.horizontalHeader().setSectionResizeMode(
            0, QHeaderView.ResizeMode.Stretch
        )
        self.grid.setColumnWidth(1, 148)
        self.grid.setColumnWidth(2, 234)
        self.grid.setAccessibleName("Preview file destinations")
        self.submit = btn("File selected", self.confirm, "gold")
        self.skip = btn("Skip all", self.skip_all)
        self.summary = text("", 13, MUTED, wrap=True)
        self.table = fill(
            panel(), row((self.summary, 1), self.skip, self.submit), self.grid
        )
        fill(root, (self.table, 1))
        self.draw()
        self.lock_controls()

    def lock_controls(self):
        for item in [
            self.folder,
            self.scan,
            self.browse,
            self.review_button,
            self.table,
        ]:
            item.setDisabled(self.busy)
        for b in self.window.content.findChildren(type(self.submit)):
            if b.property("key") == "undo":
                b.setEnabled(not self.busy and bool(self.service.history))

    def deep_change(self, value):
        self.deep = value
        self.change(self.folder.text())

    def change(self, value):
        self.preview = None
        self.root = value
        self.result = "Review the current folder before filing."
        self.note.setText(self.result)
        self.draw()

    def choose(self):
        path = QFileDialog.getExistingDirectory(
            self.window, "Choose study folder", self.root or str(Path.home())
        )
        if path:
            self.folder.setText(path)

    def draw(self):
        self.grid.setRowCount(0)
        self.table.setVisible(bool(self.preview and self.preview["rows"]))
        if not self.preview:
            return
        for i, r in enumerate(self.preview["rows"]):
            self.grid.insertRow(i)
            self.grid.setRowHeight(i, 48)
            self.grid.setItem(i, 0, QTableWidgetItem(r["name"]))
            self.grid.setItem(i, 1, QTableWidgetItem(r["method"]))
            pick = combo(
                [("Leave in place", "")] + [(f, f) for f in self.preview["folders"]],
                f"Destination for {r['name']}",
            )
            pick.setCurrentIndex(
                max(0, pick.findData(self.selection.get(r["name"], "")))
            )
            pick.currentIndexChanged.connect(
                lambda _, n=r["name"], p=pick: self.picked(n, p.currentData())
            )
            self.grid.setCellWidget(i, 2, pick)
        self.count()

    def count(self):
        n = sum(bool(v) for v in self.selection.values())
        self.submit.setEnabled(bool(n))
        self.summary.setText(
            f"{n} of {len(self.selection)} selected. Existing files will be skipped."
        )

    def picked(self, name, category):
        self.selection[name] = category
        self.count()

    def skip_all(self):
        self.selection = dict.fromkeys(self.selection, "")
        self.draw()

    def preview_files(self):
        self.dispatch(dict(action="preview", folder=self.root, deep=self.deep))

    def confirm(self):
        if not self.preview:
            return
        moves = [dict(name=name, category=v) for name, v in self.selection.items() if v]
        if not moves:
            return
        if (
            QMessageBox.question(
                self.window,
                "Confirm filing",
                f"Move {len(moves)} selected file(s) within this folder?\n{self.root}\n\nCheck the preview. Only the latest batch can be undone in this session.",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No,
            )
            == QMessageBox.StandardButton.Yes
        ):
            self.dispatch(
                dict(action="apply", ticket=self.preview["ticket"], moves=moves)
            )

    def undo(self):
        if not self.service.history:
            return
        root = self.service.history[0][0]
        if (
            QMessageBox.question(
                self.window,
                "Undo last batch",
                f"Return up to {len(self.service.history)} file(s) to {root}? Changed or occupied paths will be skipped.",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No,
            )
            == QMessageBox.StandardButton.Yes
        ):
            self.dispatch(dict(action="undo"))

    def dispatch(self, request):
        if self.busy:
            return
        self.busy = True
        self.result = (
            "Review in progress…"
            if request["action"] == "preview"
            else "Processing the confirmed files…"
        )
        self.note.setText(self.result)
        self.lock_controls()

        def run():
            try:
                result = self.service.dispatch(request)
            except (OSError, ValueError, KeyError, RuntimeError, TypeError):
                result = {
                    "error": "Check the folder and permissions. Review it again before continuing."
                }
            self.ready.emit((request["action"], result))

        Thread(target=run, daemon=True).start()

    def finished(self, reply):
        self.busy = False
        action, data = reply
        self.preview = None
        if "error" in data:
            self.result = data["error"]
        elif action == "preview":
            self.preview = data
            self.selection = {x["name"]: x["category"] for x in data["rows"]}
            self.result = (
                "Review the proposed destinations below."
                if data["rows"]
                else "This folder has no eligible files."
            )
        else:
            verb = "Moved" if action == "apply" else "Restored"
            names = data["skipped"]
            self.result = f"{verb} {data['count']} · Skipped {len(names)}."
            if names:
                self.result += (
                    " Check " + ", ".join(names[:5]) + ("…" if len(names) > 5 else "")
                )
        if self.window.page == "File desk":
            self.note.setText(self.result)
            self.draw()
            self.lock_controls()
        else:
            self.window.notify("File desk · " + self.result)
