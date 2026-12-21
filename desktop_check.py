"""Launch a real Qt window using only generated files and a disposable journal."""

import os
import sys
import tempfile
import time
from pathlib import Path
from unittest.mock import patch

os.environ["QT_QPA_PLATFORM"] = "offscreen"
sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

from PySide6.QtWidgets import QApplication, QMessageBox, QPushButton

from desktop import Journal, Window, theme


def run():
    app = QApplication([])
    theme.setup(app)
    now = [0.0]
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)
        journal = Journal(root / "journal.db")
        journal.change("sound", "no")
        w = Window(journal, True, lambda: now[0])
        w.show()
        app.processEvents()

        def click(key):
            next(
                b
                for b in w.findChildren(QPushButton)
                if b.isVisible() and b.property("key") == key
            ).click()
            app.processEvents()

        def wait():
            end = time.monotonic() + 8
            while w.files.busy and time.monotonic() < end:
                app.processEvents()
                time.sleep(0.02)
            app.processEvents()
            assert not w.files.busy

        assert not w.grab().isNull()
        w.intention.setText("Calculus")
        click("play")
        now[0] += 60
        click("play")
        assert not w.session.running and w.session.remaining == 1440
        click("play")
        click("Journal")
        now[0] += 1441
        w.tick()
        assert journal.history()[0]["label"] == "Calculus"
        journal.add("Review", 5, "2026-12-22")
        click("Planner")
        click("Start")
        assert w.session.running
        click("File desk")
        folder = root / "notes"
        folder.mkdir()
        source = folder / "velocity.pdf"
        source.write_bytes(b"disposable example")
        (folder / "uncategorised.xyz").write_bytes(b"unchanged")
        w.files.folder.setText(str(folder))
        click("Review folder")
        wait()
        assert w.files.grid.rowCount() == 2
        assert source.exists() and w.files.selection[source.name] == "Academics/Physics"
        target = folder / "Academics" / "Physics" / source.name
        with patch.object(
            QMessageBox, "question", return_value=QMessageBox.StandardButton.No
        ):
            click("File selected")
        assert source.exists() and not target.exists()
        with patch.object(
            QMessageBox, "question", return_value=QMessageBox.StandardButton.Yes
        ):
            click("File selected")
            wait()
            assert target.is_file() and not source.exists(), w.files.result
            click("undo")
            wait()
            assert source.read_bytes() == b"disposable example" and not target.exists()
        assert (folder / "uncategorised.xyz").read_bytes() == b"unchanged"
        now[0] += 61
        w.close()
        assert not w.session.running
        assert journal.db.execute("SELECT remaining FROM active").fetchone()[0] == 239
        journal.close()
        print(
            "Desktop timer, planner, journal, preview, cancel, move, undo and recovery passed."
        )


if __name__ == "__main__":
    run()
