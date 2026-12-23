import json
from datetime import datetime, timedelta
from pathlib import Path
import sys
import unittest
from unittest.mock import patch
from urllib.error import HTTPError

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from refresh import collect_starters


class RecoveryTests(unittest.TestCase):
    def setUp(self):
        self.data = ROOT / "web/data"
        self.queries = json.loads((ROOT / "web/config.json").read_text())["starter_queries"]
        self.when = datetime.fromisoformat(json.loads((self.data / "status.json").read_text())["checked_at"])

    @patch("refresh.search", side_effect=TimeoutError())
    def test_code_push_retains_only_recent_matching_examples(self, search):
        self.assertIsNone(collect_starters(self.queries, self.data, "push", self.when + timedelta(hours=35)))
        for event in ["schedule", "workflow_dispatch", None]:
            with self.assertRaises(TimeoutError):
                collect_starters(self.queries, self.data, event, self.when)
        with self.assertRaises(TimeoutError):
            collect_starters(self.queries[:1], self.data, "push", self.when)
        with self.assertRaises(TimeoutError):
            collect_starters(self.queries, self.data, "push", self.when + timedelta(hours=36))

    def test_no_mixed_snapshots_or_schema_fallback(self):
        missing = HTTPError("https://example.test/", 404, "Not Found", {}, None)
        with patch("refresh.search", side_effect=[{}, missing]):
            self.assertIsNone(collect_starters(self.queries, self.data, "push", self.when))
        with patch("refresh.search", side_effect=ValueError("schema")):
            with self.assertRaises(ValueError):
                collect_starters(self.queries, self.data, "push", self.when)
        with patch("refresh.search", return_value={"ok": True}):
            self.assertEqual(collect_starters(self.queries, self.data, "push", self.when)["captures"],
                             [{"ok": True}] * len(self.queries))
