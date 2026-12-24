import unittest

from once import studio
from transfer import canonical, meaning, teach, transfer


class TransferTests(unittest.TestCase):
    def test_field_meaning(self):
        self.assertEqual(canonical(" First name: "), canonical("given-name"))
        for meta in [
            {"type": "password", "labels": ["First Name"], "hints": []},
            {"type": "text", "labels": ["First Name"], "hints": ["surname"]},
            {"type": "text", "labels": ["First Name"], "hints": ["cc-name"]},
            {"type": "text", "labels": ["Card number"], "hints": ["firstName"]},
            {"type": "text", "labels": [], "hints": ["", "fname", ""]},
            {"type": "text", "labels": ["Address"], "hints": []},
        ]:
            self.assertIsNone(meaning(meta))

    def test_disconnected_transfer(self):
        with studio(html="<label>First name:<input></label><label>Last name:<input></label>") as page:
            sample = {"a":"One", "b":"Two"}
            with self.assertRaisesRegex(ValueError, "Unsupported"):
                teach(page, ["input", "input"], sample)
            page.context.set_offline(True)
            steps = teach(page, ["label:first-child input", "label:last-child input"], sample)
            self.assertNotIn("One", str(steps))
            row = {"a":"Red", "b":"Blue"}
            for tail in ("", "<textarea placeholder='Surname'></textarea><input aria-label=Surname>"):
                page.set_content("<input autocomplete=given-name>" + tail)
                self.assertEqual(transfer(page, steps, row), 0)
                self.assertEqual(page.locator("input").first.input_value(), "")
            page.set_content("<textarea placeholder='Surname'></textarea><input autocomplete=given-name>")
            self.assertEqual(transfer(page, steps, row), 2)
            self.assertEqual(page.locator("textarea").input_value(), "Blue")
            self.assertEqual(page.locator("input").input_value(), "Red")
