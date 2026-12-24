import json
import unittest
from hashlib import sha256
from itertools import product
from pathlib import Path

from challenge import DEV, EXAMPLE, ROWS, run
from reserved import HELDOUT


class ProposalTests(unittest.TestCase):
    def test_edit_or_leave_intact(self):
        result = run(DEV)
        for trial in result["trials"]:
            with self.subTest(case=trial["case"], width=trial["width"]):
                self.assertEqual(trial["grouped"]["result"],
                                 "complete" if trial["expected"] else "safe stop")
        for value in EXAMPLE.values():
            self.assertNotIn(value, json.dumps(result["steps"]))

    def test_published_reports(self):
        root = Path(__file__).parent
        for split, cases in [("dev", DEV), ("heldout", HELDOUT)]:
            data = json.loads((root / "evidence" / "proposals" / f"{split}.json").read_text())
            for name in ("once.py", "proposal.py", "transfer.py"):
                self.assertEqual(data["sha256"][name], sha256((root / name).read_bytes()).hexdigest())
            pending = set(product(cases, ROWS))
            for trial in data["trials"]:
                name, width = trial["case"], trial["width"]
                pending.remove((name, width))
                slots = cases[name][1]
                self.assertEqual(slots, trial["expected"])
                outcome = trial["grouped"]
                if not slots or name == "unknown synonym":
                    self.assertEqual(outcome["changed"], [])
                    self.assertEqual(outcome["result"], "abstain" if slots else "safe stop")
                else:
                    self.assertEqual(outcome["values"], [ROWS[width].get(s, "") for s in slots.split()])
                    self.assertEqual(outcome["result"], "complete")
            self.assertFalse(pending)
