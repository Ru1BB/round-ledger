"""Examples are editorial expectations independent of the importer."""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from ledger import loads, reconcile


def fixture(name):
    return (ROOT / "fixtures" / name).read_text(encoding="utf-8")


class EditorialDesk(unittest.TestCase):
    def test_final_sheet(self):
        result = reconcile(loads(fixture("final.json")))
        self.assertEqual(result, json.loads(fixture("expected.json")))

    def test_rewind_can_end_the_series(self):
        # If the official seals immediately after the second rewind, keep the prefix.
        prefix = loads(fixture("final.json"))[:7]
        self.assertEqual(prefix[-1], {"kind": "rewind", "to": "a3"})
        result = reconcile(prefix + [{"kind": "seal"}])
        self.assertEqual(result["score"], {"amber": 1, "blue": 1})
        self.assertEqual([r["attempt"] for r in result["rounds"]], ["a1", "a2"])
        self.assertEqual([c["kill"] for c in result["clips"]], ["first"])
        self.assertEqual(result["voided"], ["a3", "a4", "b4"])

    def test_old_target_is_not_its_replacement(self):
        with self.assertRaisesRegex(ValueError, "inactive rewind target"):
            reconcile(loads(fixture("stale-target.json")))
