"""StudySync Engine • Python native desktop launcher."""

import argparse
import sys
from datetime import date, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory

from PySide6.QtCore import QLockFile, QStandardPaths, QTimer
from PySide6.QtWidgets import QApplication, QMessageBox

from native import theme
from native.journal import Journal
from native.window import Window


def sample(journal):
    today = date.today()
    for i, (label, minutes) in enumerate(
        [("Electric fields", 50), ("Differentiation", 25), ("Japanese vocabulary", 15)]
    ):
        journal.add(label, minutes, (today + timedelta(days=i)).isoformat())
    with journal.db as db:
        for i, minutes in enumerate([25, 50, 40, 25, 75, 50, 35]):
            db.execute(
                "INSERT INTO completed(token,ended,label,minutes) VALUES(?,?,?,?)",
                (
                    str(i),
                    (today - timedelta(days=6 - i)).isoformat() + "T09:00:00",
                    "Sample study session",
                    minutes,
                ),
            )


def run():
    parser = argparse.ArgumentParser()
    parser.add_argument("--smoke", action="store_true")
    parser.add_argument("--demo", action="store_true")
    args = parser.parse_args()
    app = QApplication(sys.argv[:1])
    app.setApplicationName("StudySync Engine")
    theme.setup(app)
    tmp = TemporaryDirectory() if args.demo or args.smoke else None
    base = (
        Path(tmp.name)
        if tmp
        else Path(
            QStandardPaths.writableLocation(
                QStandardPaths.StandardLocation.AppLocalDataLocation
            )
        )
    )
    base.mkdir(parents=True, exist_ok=True)
    lock = QLockFile(str(base / "desktop.lock"))
    lock.setStaleLockTime(0)
    if not lock.tryLock(100):
        if not args.smoke:
            QMessageBox.information(
                None,
                "StudySync",
                "Close the other StudySync window or check the data folder.",
            )
        return 1
    store = None
    try:
        store = Journal(base / "journal.sqlite3")
        if tmp:
            sample(store)
        window = Window(store, temporary=bool(tmp))
        window.show()
        if args.smoke:
            window.play()
            assert window.session.running
            QTimer.singleShot(500, app.quit)
        return app.exec()
    except Exception as error:
        if args.smoke:
            raise
        QMessageBox.critical(None, "Cannot open StudySync", str(error))
        return 1
    finally:
        if store:
            store.close()
        lock.unlock()
        if tmp:
            tmp.cleanup()


if __name__ == "__main__":
    sys.exit(run())
