"""Audit the action trace and published app observations without downloading apps."""
import json
import unittest
from itertools import product
from pathlib import Path

from .agent import compile_trace
from .apps import APPS
from .reserved import CASES
from .run import DEV, EXAMPLE, hashes, oracle


class TransferAudit(unittest.TestCase):
    def test_ambiguous_demo(self):
        with self.assertRaises(ValueError):
            compile_trace([], {"first": "Cue", "second": "Cue"})

    def test_recorded_references(self):
        events = [{"op": "create", "value": "Draft"},
                  {"op": "rename", "target": "Draft", "value": "Final"},
                  {"op": "complete", "target": "Final"}]
        steps = compile_trace(events, dict(initial="Draft", revised="Final"))
        self.assertEqual(steps[1]["target"], steps[0]["value"])
        self.assertEqual(steps[2]["target"], steps[1]["value"])

    def test_reports(self):
        folder = Path(__file__).parent / "evidence"
        for split, cases, apps, baseline in [
            ("dev", DEV, ["react", "mdn"], 1),
            ("heldout", CASES, APPS, 2),
        ]:
            data = json.loads((folder / f"{split}.json").read_text())
            self.assertEqual(data["sha256"], hashes())
            self.assertEqual(data["example"], EXAMPLE)
            self.assertEqual([x["op"] for x in data["steps"]],
                             ["create", "create", "rename", "complete", "filter", "filter", "filter"])
            for text in EXAMPLE.values():
                self.assertNotIn(text, json.dumps(data["steps"]))
            lookup = {name: (width, seeds, row) for name, width, seeds, row in cases}
            pending = set(product(apps, lookup, ["indexed", "bound"]))
            indexed = 0
            for t in data["trials"]:
                pending.remove((t["app"], t["case"], t["strategy"]))
                self.assertEqual(lookup[t["case"]], (t["width"], t["seeds"], t["row"]))
                initial = [["Eat", True], ["Sleep", False], ["Repeat", False]] if t["app"] == "mdn" else []
                self.assertEqual(t["before"], initial + [[s, False] for s in t["seeds"]])
                if t["case"] == "collision":
                    self.assertEqual(t["observed"], [t["before"]])
                    self.assertEqual(t["status"], "declined")
                    continue
                self.assertEqual(len(t["observed"]), 7)
                passed = t["observed"] == oracle(t["before"], t["row"])
                self.assertEqual(t["status"], "pass" if passed else "mismatch")
                if t["strategy"] == "bound":
                    self.assertTrue(passed)
                elif passed:
                    indexed += 1
            self.assertFalse(pending)
            self.assertEqual(indexed, baseline)
