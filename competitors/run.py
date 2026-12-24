"""Replay identical actions with two task lookup strategies and score every view."""
import argparse
import json
from hashlib import sha256
from pathlib import Path

from playwright.sync_api import sync_playwright, Error
from .agent import add, admissible, apply, teach
from .apps import app, APPS

EXAMPLE = dict(later="Write credits", draft="Rough cut", final="Cut trailer")
DEV = [
    ("studio", 740, [], dict(later="Print maps", draft="Venue", final="Book venue")),
    ("prefilled", 390, ["Sound check"], dict(later="Hang lights", draft="Call DJ", final="Book DJ")),
]


def snapshot(page):
    # Read the rendered UI independently of the task locator and the app's data store.
    return page.evaluate("""() => Array.from(document.querySelectorAll('li'))
        .filter(li => li.offsetHeight && li.querySelector('input[type=checkbox]'))
        .map(li => [li.querySelector('label').textContent, li.querySelector('input').checked])""")


def oracle(before, row):
    first = before + [[row["later"], False]]
    both = first + [[row["draft"], False]]
    renamed = first + [[row["final"], False]]
    done = first + [[row["final"], True]]
    return [first, both, renamed, done, [x for x in done if x[1]], [x for x in done if not x[1]], done]


def trial(page, steps, row, indexed, frame):
    before = snapshot(page)
    frame("Start")
    if not admissible(page, steps, row):
        return dict(status="declined", before=before, observed=[snapshot(page)])
    expected = oracle(before, row)
    observed = []
    for step in steps:
        try:
            apply(page, step, row, indexed)
        except (Error, ValueError) as exc:
            return dict(status=type(exc).__name__, before=before, observed=observed + [snapshot(page)])
        observed.append(snapshot(page))
        frame(step["op"])
    return dict(status="pass" if observed == expected else "mismatch",
                before=before, observed=observed)


def hashes():
    return {name: sha256(Path(__file__).with_name(name).read_bytes()).hexdigest()
            for name in ("agent.py", "apps.py", "run.py")}


def run(browser, cases, destinations, capture):
    with app(browser, "react", 740) as page:
        steps = teach(page, EXAMPLE, lambda _: capture("react", page))
        assert snapshot(page) == oracle([], EXAMPLE)[-1]
    trials = []
    for dest in destinations:
        for name, width, seeds, row in cases:
            for strategy in ("indexed", "bound"):
                with app(browser, dest, width) as page:
                    for seed in seeds:
                        add(page, seed)
                    def frame(_):
                        if strategy == "bound" and name == "studio" and dest == "mdn":
                            capture("mdn", page)
                    result = trial(page, steps, row, strategy == "indexed", frame)
                    trials.append(dict(app=dest, case=name, width=width, strategy=strategy,
                                       row=row, seeds=seeds, **result))
    return dict(chromium=browser.version, sha256=hashes(), example=EXAMPLE, steps=steps, trials=trials)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--heldout", action="store_true")
    parser.add_argument("--gif", action="store_true")
    parser.add_argument("--out", type=Path, default=Path(".local/competitors"))
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    frames = {"react": [], "mdn": []}

    def capture(dest, page):
        if args.gif:
            page.mouse.move(0, 0)
            frames[dest].append(page.screenshot(full_page=True))

    cases, destinations = DEV, ["react", "mdn"]
    if args.heldout:
        from .reserved import CASES
        cases, destinations = CASES, list(APPS)
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        data = run(browser, cases, destinations, capture)
        if args.gif and not args.heldout:
            from .film import render
            render(browser, frames, args.out / "transfer.gif")
        browser.close()
    path = args.out / ("heldout.json" if args.heldout else "dev.json")
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n")
    for t in data["trials"]:
        print(t["app"], t["case"], t["strategy"], t["status"])
    if any(t["strategy"] == "bound" and t["status"] != ("declined" if t["case"] == "collision" else "pass")
           for t in data["trials"]):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
