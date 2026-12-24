"""Compare original exact replay to grouped proposal replay on offline Chromium."""
import argparse
import json
from collections import Counter
from hashlib import sha256
from pathlib import Path

from playwright.sync_api import TimeoutError as BrowserTimeout

from once import RECORDER, learn, replay, studio
from proposal import fill

EXAMPLE = {"topic": "Design", "heading": "Making Maps", "body": "Drawing a city by hand."}
ROWS = {
    1100: {"topic": "Systems", "heading": "Cold Starts", "body": "Measuring startup time."},
    390: {"topic": "Tools", "heading": "Ink & Code", "body": "Plotting curves on paper."},
}
TITLE = '<label>Talk title<input autocomplete="off"></label>'
TEXT = '<label>Abstract<input autocomplete="off"></label>'
TRACK = '<label>Track<input autocomplete="off"></label>'
BASE = TITLE + TEXT + TRACK
ALT = ('<textarea aria-label="Talk summary"></textarea>'
       '<input aria-label="Topic area"><input aria-label="Session title">')


def group(body, legend="Talk proposal"):
    return f"<fieldset><legend>{legend}</legend>{body}</fieldset>"


# Expected slots are in DOM order. A dash marks a distractor. None requires zero edits.
DEV = {
    "control": (BASE, "heading body topic"),
    "moved": (TEXT + TRACK + TITLE, "body topic heading"),
    "renamed": (ALT, "body topic heading"),
    "archive": (group(BASE, "Past talks") + group(ALT), "- - - body topic heading"),
    "missing": (TRACK + TITLE, None),
    "duplicate": (BASE + TITLE, None),
    "split": (group(TRACK) + group(TITLE + TEXT), None),
    "two drafts": (group(BASE) + group(ALT), None),
}


def demonstrate(page):
    page.set_content(group(BASE))
    page.evaluate(RECORDER)
    for label, value in zip(("Track", "Talk title", "Abstract"), EXAMPLE.values(), strict=True):
        el = page.get_by_label(label, exact=True)
        el.fill(value)
        el.blur()
    return learn(page.evaluate("onceActions"), EXAMPLE)


def trial(page, actor, steps, row, html, order):
    page.set_content(html)
    controls = page.locator("input,textarea")
    values = "els => els.map(x => x.value)"
    before = controls.evaluate_all(values)
    expected = before.copy()
    if order:
        expected = [row.get(slot, v) for v, slot in zip(before, order.split(), strict=True)]
    stopped = False
    if page.evaluate("navigator.onLine"):
        raise RuntimeError("Trial requires offline Chromium")
    if actor is replay:
        try:
            replay(page, steps, row)
        except (ValueError, BrowserTimeout):
            stopped = True
    else:
        stopped = not actor(page, steps, row)
    after = controls.evaluate_all(values)
    changed = [i for i, (a, b) in enumerate(zip(before, after, strict=True)) if a != b]
    if after == expected:
        result = "complete" if order else "safe stop"
    elif not changed:
        result = "abstain"
    else:
        result = "wrong or partial"
    return dict(result=result, changed=changed, stopped=stopped, values=after)


def run(cases):
    digest = {f: sha256(Path(__file__).with_name(f).read_bytes()).hexdigest()
              for f in ("once.py", "transfer.py", "proposal.py")}
    with studio(html="<main></main>") as page:
        page.context.set_offline(True)
        steps = demonstrate(page)
        trials = []
        for width, row in ROWS.items():
            page.set_viewport_size({"width": width, "height": 800})
            for name, (html, order) in cases.items():
                trials.append(dict(case=name, width=width, expected=order,
                                   exact=trial(page, replay, steps, row, html, order),
                                   grouped=trial(page, fill, steps, row, html, order)))
        return dict(sha256=digest, engine=page.context.browser.version, steps=steps,
                    rows=ROWS, trials=trials)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path(".local/proposals"))
    parser.add_argument("--heldout", action="store_true")
    args = parser.parse_args()
    cases = DEV
    if args.heldout:
        from reserved import HELDOUT
        cases = HELDOUT
    report = run(cases)
    args.out.mkdir(parents=True, exist_ok=True)
    path = args.out / ("heldout.json" if args.heldout else "dev.json")
    path.write_text(json.dumps(report, indent=2) + "\n")
    for strategy in ("exact", "grouped"):
        print(strategy, Counter(t[strategy]["result"] for t in report["trials"]))
    if any(t["grouped"]["result"] == "wrong or partial" for t in report["trials"]):
        raise SystemExit(1)
