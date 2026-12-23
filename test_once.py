import json
import unittest

from once import RECORDER, SAMPLE, bind, demonstrate, learn, replay, studio
from noca import resolve


class OnceTests(unittest.TestCase):
    def test_example_is_not_saved(self):
        steps = demonstrate()
        for v in SAMPLE.values():
            self.assertNotIn(v, json.dumps(steps))
        self.assertEqual([s["slot"] for s in steps if "slot" in s], ["place","doors","event"])

    def test_ambiguous_or_incomplete_example(self):
        event = {"role":"textbox", "name":"Room", "value":"foo"}
        for example in ({"a":"foo","b":"foo"}, {"a":"foo","b":"bar"}, {"a":"unknown"}):
            with self.assertRaises(ValueError):
                learn([event], example)

    def test_reject_missing_keys(self):
        with self.assertRaises(ValueError):
            bind([{"slot":"title"}], {})

    def test_noca_index(self):
        state = "|SHADOW(open)|[3]<input aria-label=Doors name=control-0 required=true />"
        self.assertEqual(resolve(state, "textbox", "Doors"), 3)
        self.assertIsNone(resolve(state, "textbox", "Door"))
        self.assertIsNone(resolve(state, "button", "Doors"))
        with self.assertRaises(ValueError):
            resolve(state + "\n" + state, "textbox", "Doors")

    def test_other_form(self):
        html = """<input type=password autocomplete=off aria-label=Secret>
        <label>Author<input autocomplete=off></label>
        <button onclick="document.title=document.querySelector('label input').value">Sign</button>"""
        with studio(html=html) as p:
            p.evaluate(RECORDER)
            p.get_by_label("Secret").fill("sensitive")
            p.get_by_label("Author").fill("Lee")
            p.get_by_role("button").click()
            events = p.evaluate("onceActions")
            self.assertNotIn("sensitive", str(events))
            steps = learn(events, {"person":"Lee"})
        with studio(html=html) as p:
            replay(p, steps, {"person":"Ash"})
            self.assertEqual(p.title(), "Ash")
