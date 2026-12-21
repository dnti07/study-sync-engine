"""StudySync Engine • native focus, planning, file review and journal."""

import sqlite3
import time
from datetime import date

from PySide6.QtCore import QDate, QSize, Qt, QTimer
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QDateEdit,
    QDialog,
    QFileDialog,
    QMainWindow,
    QMessageBox,
    QPlainTextEdit,
    QScrollArea,
    QSpinBox,
    QVBoxLayout,
)

from .dial import Dial
from .files import Files
from .journal import Session, display_time
from .theme import (
    GOLD,
    MINT,
    MUTED,
    Week,
    box,
    btn,
    column,
    combo,
    eyebrow,
    field,
    fill,
    panel,
    row,
    rule,
    symbol,
    text,
    title,
)


def number(value, minimum=1, maximum=180):
    item = QSpinBox()
    item.setRange(minimum, maximum)
    item.setValue(value)
    item.setSuffix(" min")
    return item


class Window(QMainWindow):
    def __init__(self, journal, temporary=False, clock=time.monotonic):
        super().__init__()
        self.journal = journal
        self.session = Session(journal, clock)
        self.files = Files(self)
        self.minutes = 25
        self.task = None
        self.draft = ""
        self.rest = False
        self.temporary = temporary
        self.page = "Focus room"
        self.last_save = clock()
        self.day = date.today()
        self.alerts = journal.setting("sound", "yes") == "yes"
        self.setWindowTitle("StudySync Engine  ·  Focus room")
        self.resize(1280, 874)
        self.setMinimumSize(870, 605)
        self.message = text("", 13, MINT, wrap=True)
        self.message.hide()
        self.banner = QTimer(self, interval=6000, singleShot=True)
        self.banner.timeout.connect(self.message.hide)
        self.side = box(True, 6, 17, "side")
        self.side.setFixedWidth(206)
        badge = text("")
        badge.setPixmap(symbol("logo", GOLD, 37).pixmap(37, 37))
        fill(
            self.side,
            9,
            row(
                badge,
                column(title("StudySync", 29), eyebrow("Engine   /   III"), space=2),
                None,
            ),
            29,
            eyebrow("Workspace", MUTED),
            4,
        )
        self.links = {}
        for view in ["Focus room", "Planner", "File desk", "Journal"]:
            b = btn("   " + view, lambda v=view: self.go(v), "nav", view)
            b.setCheckable(True)
            b.setIconSize(QSize(21, 21))
            self.links[view] = b
            fill(self.side, b)
        self.small = btn("", lambda: self.go("Focus room"), "link")
        self.small.hide()
        sound = QCheckBox("Completion sound")
        sound.setChecked(self.alerts)
        sound.toggled.connect(self.sound)
        fill(
            self.side,
            None,
            self.small,
            16,
            sound,
            13,
            rule(),
            8,
            eyebrow("Sample / Temporary" if temporary else "Private   /   Local", MINT),
            5,
        )
        self.area = QScrollArea()
        self.area.setWidgetResizable(True)
        self.setCentralWidget(
            row(self.side, (column(self.message, (self.area, 1), space=0), 1), space=0)
        )
        self.navigation_day = text(self.day.strftime("%A   /   %d %B %Y"), 13, MUTED)
        self.go("Focus room")
        self.clock = QTimer(self, interval=180)
        self.clock.timeout.connect(self.tick)
        self.clock.start()

    def sound(self, value):
        self.alerts = value
        self.journal.change("sound", "yes" if value else "no")

    def notify(self, value):
        self.message.setText("      " + value)
        self.message.setMinimumHeight(40)
        self.message.show()
        self.banner.start()

    def go(self, page):
        self.page = page
        for key, b in self.links.items():
            b.setChecked(key == page)
            b.setIcon(symbol(key, GOLD if key == page else MUTED))
        self.content = box(True, 17, 28, "page")
        self.content.layout().setAlignment(Qt.AlignmentFlag.AlignTop)
        self.navigation_day = text(
            date.today().strftime("%A   /   %d %B %Y"), 13, MUTED
        )
        fill(
            self.content,
            row(eyebrow("StudySync   /   " + page), None, self.navigation_day),
        )
        {
            "Focus room": self.focus,
            "File desk": self.files.show,
            "Planner": self.planner,
            "Journal": self.log,
        }[page]()
        old = self.area.takeWidget()
        if old:
            old.deleteLater()
        self.area.setWidget(self.content)
        self.area.verticalScrollBar().setValue(0)
        self.sync()

    def focus(self):
        session = self.session.item
        self.dial = Dial()
        self.dial.setMaximumHeight(365)
        self.intention = field("What will you work on?", 120)
        self.intention.setText(session["label"] if session else self.draft)
        self.intention.textChanged.connect(self.edit)
        self.intention.returnPressed.connect(self.play)
        self.intention.setEnabled(not session and not self.rest)
        self.mode = combo(
            [("Focus", False), ("Break", True)],
            "Timer mode",
            int(session["rest"] if session else self.rest),
        )
        self.mode.activated.connect(self.set_mode)
        self.mode.setEnabled(not session)
        current = session["minutes"] if session else self.minutes
        self.duration = number(current)
        self.duration.setAccessibleName("Custom duration")
        self.duration.valueChanged.connect(self.custom)
        self.duration.setEnabled(not session)
        self.start = btn("Begin session", self.play, "gold", "play")
        self.stop = btn("Reset", self.reset)
        self.presets = []
        for n in [5, 10, 15, 20] if self.mode.currentData() else [15, 25, 50, 90]:
            b = btn(
                str(n),
                lambda m=n: self.duration.setValue(m),
                "gold" if n == current else "",
            )
            b.setAccessibleName(str(n) + " minutes")
            b.setEnabled(not session)
            self.presets.append(b)
        clock = fill(
            panel(11, 22),
            row(eyebrow("Session clock"), None, self.mode),
            self.dial,
            row(*self.presets, (self.duration, 1)),
            self.intention,
            row((self.start, 1), self.stop),
        )
        summary = self.journal.weekly()
        total = summary[-1][1]
        finished = [
            r
            for r in self.journal.history()
            if r["ended"][:10] == date.today().isoformat()
        ]
        goal = int(self.journal.setting("goal", "90"))
        progress = fill(
            panel(),
            row(eyebrow("Today's focus"), None, btn("Set goal", self.goal, "link")),
            row(
                title(str(total), 55, GOLD),
                text("of " + str(goal) + " minutes", 15, MUTED),
                None,
            ),
            Week(summary),
            text(
                f"{len(finished)} completed sessions today   /   Last 7 days",
                12,
                MUTED,
                wrap=True,
            ),
        )
        plan = fill(
            panel(),
            row(
                title("Up next", 33),
                None,
                btn("Planner   →", lambda: self.go("Planner"), "link"),
            ),
        )
        tasks = [t for t in self.journal.plans() if not t["finished"]]
        if not tasks:
            fill(
                plan,
                text(
                    "Turn a chapter, problem set or revision goal into a timed session.",
                    14,
                    MUTED,
                    wrap=True,
                ),
                btn("Plan a session   +", self.add_task, "link"),
            )
        for item in tasks[:3]:
            fill(
                plan,
                rule(),
                row(
                    (
                        column(
                            text(item["label"], 14, strong=True, wrap=True),
                            text(
                                str(item["minutes"]) + " min    /    " + item["due"],
                                12,
                                MUTED,
                            ),
                        ),
                        1,
                    ),
                    btn("Start", lambda t=item: self.start_plan(t), "link"),
                ),
            )
        fill(plan, None)
        fill(
            self.content,
            row(
                title("The focus room.", 48),
                None,
                btn("Plan a session   +", self.add_task),
            ),
            row((clock, 6), (column(progress, plan, space=16), 4), space=18),
        )

    def edit(self, value):
        self.draft = value

    def custom(self, value):
        self.minutes = value
        for b in self.presets:
            b.setObjectName("gold" if b.text() == str(value) else "")
            b.style().unpolish(b)
            b.style().polish(b)
        self.sync()

    def set_mode(self, index):
        self.rest = bool(index)
        self.minutes = 5 if self.rest else 25
        self.go("Focus room")

    def sync(self):
        item = self.session.item
        left = self.session.remaining if item else self.minutes * 60
        if item:
            self.small.setText(
                ("Break" if item["rest"] else "Focus") + "    " + display_time(left)
            )
        self.small.setVisible(bool(item) and self.page != "Focus room")
        if self.page != "Focus room":
            return
        phase = "Ready"
        if item:
            phase = (
                ("Break" if item["rest"] else "Focus")
                if self.session.running
                else "Paused"
            )
        elif self.rest:
            phase = "Break"
        self.dial.set_time(
            left, 60 * (item["minutes"] if item else self.minutes), phase
        )
        self.start.setText(
            ("Pause" if self.session.running else "Resume")
            if item
            else ("Begin break" if self.rest else "Begin session") + "   →"
        )
        self.stop.setEnabled(bool(item))

    def play(self):
        if not self.session.item:
            self.session.start(self.draft, self.minutes, rest=self.rest)
            self.go("Focus room")
        elif self.session.running:
            self.session.pause()
        else:
            self.session.resume()
        self.sync()

    def start_plan(self, item):
        if self.session.item:
            self.notify("Finish or reset your active session first.")
            return
        self.session.start(item["label"], item["minutes"], item["id"])
        self.go("Focus room")

    def reset(self):
        if not self.session.item:
            return
        if (
            QMessageBox.question(
                self,
                "Reset session",
                "Discard this session without logging it?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No,
            )
            == QMessageBox.StandardButton.Yes
        ):
            self.session.reset()
            self.go("Focus room")

    def tick(self):
        try:
            item = self.session.finish_if_due()
            if item:
                if self.alerts:
                    QApplication.beep()
                self.notify(
                    "Break complete."
                    if item["rest"]
                    else str(item["minutes"]) + " minutes saved to your journal."
                )
                if not item["rest"]:
                    self.draft = ""
                self.rest = False
                self.minutes = 25 if item["rest"] else item["minutes"]
                if self.page != "File desk":
                    self.go(self.page)
            if self.session.running and self.session.clock() - self.last_save > 12:
                self.session.checkpoint()
                self.last_save = self.session.clock()
            if self.day != date.today():
                self.day = date.today()
                self.navigation_day.setText(self.day.strftime("%A   /   %d %B %Y"))
                if self.page == "Focus room":
                    self.go(self.page)
            self.sync()
        except sqlite3.Error:
            self.clock.stop()
            self.notify(
                "Could not update the journal. Check disk space and reopen the application."
            )

    def dialog(self, heading, fields, commit):
        d = QDialog(self)
        d.setWindowTitle(heading)
        d.setMinimumWidth(424)
        form = QVBoxLayout(d)
        card = fill(panel(), title(heading, 36))
        form.addWidget(card)
        for key, item in fields:
            item.setAccessibleName(key)
            fill(card, column(text(key, 13, MUTED), item))
        problem = text("", 13, "#f5aa80", wrap=True)

        def apply():
            try:
                commit()
            except ValueError as e:
                problem.setText(str(e))
                return
            except sqlite3.Error:
                problem.setText("Cannot save. Check the local data folder.")
                return
            d.accept()

        save = btn("Save", apply, "gold")
        save.setDefault(True)
        fill(card, problem, row(None, btn("Cancel", d.reject), save))
        if d.exec():
            self.go(self.page)

    def goal(self):
        minutes = number(int(self.journal.setting("goal", 90)), 1, 1440)
        self.dialog(
            "Daily goal",
            [("Focus minutes", minutes)],
            lambda: self.journal.change("goal", minutes.value()),
        )

    def add_task(self):
        label = field("Intention", 120)
        duration = number(25)
        due = QDateEdit(QDate.currentDate())
        due.setDisplayFormat("ddd, d MMM yyyy")
        due.setCalendarPopup(True)
        self.dialog(
            "Plan a session",
            [("Intention", label), ("Session length", duration), ("Study date", due)],
            lambda: self.journal.add(
                label.text(), duration.value(), due.date().toString("yyyy-MM-dd")
            ),
        )

    def planner(self):
        fill(
            self.content,
            row(
                title("Study plan", 45),
                None,
                btn("Plan a session   +", self.add_task, "gold"),
            ),
            text(
                "Starting a planned timer completes the task when time runs out. Marking a task done manually adds no minutes.",
                13,
                MUTED,
                wrap=True,
            ),
        )
        plans = self.journal.plans()
        for done in (0, 1):
            card = fill(panel(), eyebrow("Finished" if done else "Open sessions"))
            for t in plans:
                if t["finished"] != done:
                    continue

                def toggle(k=t["id"]):
                    self.journal.toggle(k)
                    self.go("Planner")

                actions = row(btn("Reopen" if done else "Mark done", toggle, "link"))
                if not done:
                    fill(actions, btn("Start", lambda item=t: self.start_plan(item)))
                fill(
                    card,
                    rule(),
                    row(
                        (
                            column(
                                text(t["label"], 16, strong=True, wrap=True),
                                text(
                                    t["due"] + "   /   " + str(t["minutes"]) + " min",
                                    13,
                                    MUTED,
                                ),
                            ),
                            1,
                        ),
                        actions,
                    ),
                )
            if card.layout().count() == 1:
                fill(card, text("No sessions here yet.", 14, MUTED))
            fill(self.content, card)

    def annotate(self, item):
        note = QPlainTextEdit()
        note.setPlainText(item["note"])
        self.dialog(
            "Reflection",
            [("What did you learn?  ·  800 characters", note)],
            lambda: self.journal.annotate(item["token"], note.toPlainText()),
        )

    def export(self):
        path, _ = QFileDialog.getSaveFileName(
            self, "Export journal", "StudySync-journal.csv", "CSV (*.csv)"
        )
        if path:
            try:
                self.journal.export(path)
            except OSError:
                self.notify("Could not write this file.")
                return
            self.notify("Journal exported.")

    def log(self):
        entries = self.journal.history()
        fill(
            self.content,
            row(title("Journal", 45), None, btn("Export CSV", self.export, "gold")),
        )
        header = fill(
            panel(),
            eyebrow("Recent sessions"),
            text(
                "Showing up to 100 recent sessions. Export includes all completed sessions.",
                13,
                MUTED,
                wrap=True,
            ),
        )
        if not entries:
            fill(header, text("Finish a focus session to see it here.", 15, MUTED))
        for item in entries[:100]:
            fill(
                header,
                rule(),
                row(
                    text(str(item["minutes"]) + " min", 17, GOLD, mono=True),
                    12,
                    (
                        column(
                            text(item["label"], 15, strong=True, wrap=True),
                            text(item["ended"].replace("T", "   /   "), 13, MUTED),
                        ),
                        1,
                    ),
                    btn(
                        "Edit note" if item["note"] else "Add note",
                        lambda i=item: self.annotate(i),
                        "link",
                    ),
                ),
            )
            if item["note"]:
                fill(header, text(item["note"], 13, MINT, wrap=True))
        fill(self.content, header)

    def closeEvent(self, event):
        if self.files.busy:
            self.notify("Wait for the file operation to finish before closing.")
            event.ignore()
            return
        try:
            self.session.pause()
        except sqlite3.Error:
            self.notify("Unable to save this session. Check disk space before closing.")
            event.ignore()
            return
        self.clock.stop()
        super().closeEvent(event)
