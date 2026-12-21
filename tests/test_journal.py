import csv
import sys
import unittest
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from native.journal import Journal, Session, display_time


class JournalChecks(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name) / "journal.db"
        self.j = Journal(self.path)
        self.addCleanup(lambda: self.j.close())
        self.now = 0
        self.clock = Session(self.j, lambda: self.now)

    def test_pause_and_resume_after_restart(self):
        self.clock.start("Maths", 25)
        self.now += 15.3
        self.clock.pause()
        self.j.close()
        self.now += 600
        self.j = Journal(self.path)
        session = Session(self.j, lambda: self.now)
        self.assertFalse(session.running)
        self.assertEqual(display_time(session.remaining), "24:45")
        session.resume()
        self.now += 1486
        self.assertIsNotNone(session.finish_if_due())
        self.assertIsNone(session.finish_if_due())
        self.assertEqual(len(self.j.history()), 1)
        self.assertEqual(self.j.weekly()[-1][1], 25)

    def test_reset_and_break_do_not_log_work(self):
        self.clock.start("Study", 10)
        self.now += 35
        self.clock.reset()
        self.clock.start("Rest", 1, rest=True)
        self.now += 61
        self.assertTrue(self.clock.finish_if_due()["rest"])
        self.assertEqual(self.j.history(), [])

    def test_planned_session_and_reflection(self):
        goal = self.j.add("=2+2", 15, date.today().isoformat())
        self.clock.start("=2+2", 15, task=goal)
        self.now += 900
        item = self.clock.finish_if_due()
        self.assertEqual(self.j.plans()[0]["finished"], 1)
        self.j.annotate(item["token"], "@private")
        path = self.path.with_suffix(".csv")
        self.j.export(path)
        with path.open(encoding="utf-8-sig") as out:
            data = list(csv.reader(out))
        self.assertEqual(data[1][1:], ["'=2+2", "15", "'@private"])
        self.j.toggle(goal)
        self.assertEqual(self.j.plans()[0]["finished"], 0)

    def test_disallow_two_active_sessions_and_bad_durations(self):
        for value in [0, -1, 181, True]:
            with self.assertRaises(ValueError):
                self.clock.start("Invalid", value)
        self.clock.start("First", 1)
        with self.assertRaises(ValueError):
            self.clock.start("Second", 1)
        self.assertEqual(self.clock.item["label"], "First")
