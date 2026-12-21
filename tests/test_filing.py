import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from filing import FilingDesk


class StudyNotes(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.desk = FilingDesk()
        self.source = self.root / "velocity.pdf"
        self.source.write_bytes(b"first")
        self.dest = self.root / "Academics/Physics/velocity.pdf"
        self.payload = {"action": "preview", "folder": str(self.root)}

    def prepare(self):
        preview = self.desk.dispatch(self.payload)
        self.assertEqual(preview["rows"][0]["category"], "Academics/Physics")
        return {
            "action": "apply",
            "ticket": preview["ticket"],
            "moves": [{"name": self.source.name, "category": "Academics/Physics"}],
        }

    def test_round_trip_and_no_replay(self):
        body = self.prepare()
        self.assertTrue(self.source.exists())
        self.assertEqual(self.desk.dispatch(body)["count"], 1)
        self.assertEqual(self.dest.read_bytes(), b"first")
        self.assertIn("error", self.desk.dispatch(body))
        self.assertEqual(self.desk.undo()["count"], 1)
        self.assertEqual(self.source.read_bytes(), b"first")

    def test_undo_keeps_both_copies(self):
        self.desk.dispatch(self.prepare())
        self.source.write_bytes(b"another")
        self.assertEqual(self.desk.undo()["count"], 0)
        self.assertEqual(self.dest.read_bytes(), b"first")
        self.assertEqual(self.source.read_bytes(), b"another")
        self.source.unlink()
        self.dest.write_bytes(b"changed")
        self.assertEqual(self.desk.undo()["count"], 0)

    def test_changed_or_collision(self):
        body = self.prepare()
        self.source.write_bytes(b"new content")
        self.assertEqual(self.desk.dispatch(body)["count"], 0)
        self.dest.parent.mkdir(parents=True)
        self.dest.write_bytes(b"already here")
        self.assertEqual(self.desk.dispatch(self.prepare())["count"], 0)
        self.assertEqual(self.dest.read_bytes(), b"already here")

    def test_traversal(self):
        for field in ("name", "category"):
            payload = self.prepare()
            payload["moves"][0][field] = "../other"
            with self.assertRaises(ValueError):
                self.desk.dispatch(payload)
        self.assertTrue(self.source.exists())

    def test_link_outside(self):
        with tempfile.TemporaryDirectory() as other:
            try:
                os.symlink(other, self.root / "Academics", target_is_directory=True)
            except OSError:
                self.skipTest("Cannot create links on this platform")
            with self.assertRaises(ValueError):
                self.desk.dispatch(self.prepare())
            self.assertEqual(list(Path(other).iterdir()), [])

    def test_tied_subject_keywords_need_a_decision(self):
        self.assertIsNone(self.desk.scanner._analyze_text("velocity calculus"))

    def test_ambiguous_pdf(self):
        (self.root / "example.pdf").write_bytes(b"not a PDF")
        self.assertFalse(
            self.desk.dispatch(dict(self.payload, deep=True))["rows"][0]["category"]
        )
