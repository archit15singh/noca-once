"""Reproduce the published cross-site matrix with synthetic values only."""
import argparse
import json
from hashlib import sha256
from pathlib import Path

from playwright.sync_api import sync_playwright, Error
from once import RECORDER, learn
from transfer import offline, teach, transfer

# These locators are for demonstrations, readiness and scoring only.
OLD = {
    "selenium": ("https://www.selenium.dev/selenium/web/web-form.html", ["#my-text-id", "textarea"]),
    "httpbin": ("https://httpbin.org/forms/post", ["[name=custname]", "[name=comments]"]),
    "w3schools": ("https://www.w3schools.com/html/html_forms.asp", ["#fname", "#lname"]),
    "demoqa": ("https://demoqa.com/text-box", ["#userName", "#currentAddress"]),
    "webdriver": ("https://www.webdriveruniversity.com/Contact-Us/contactus.html",
                  ["[name=first_name]", "[name=last_name]"]),
}
NEW = {
    "bootstrap": ("https://getbootstrap.com/docs/5.3/examples/checkout/", ["#firstName", "#lastName"]),
    "practice": ("https://demoqa.com/automation-practice-form", ["#firstName", "#lastName"]),
    "testautomation": ("https://testautomationpractice.blogspot.com/", ["#name", "#textarea"]),
}
EXTRA = {
    "tutorialspoint": ("https://www.tutorialspoint.com/selenium/practice/register.php",
                       ["#firstname", "#lastname"]),
    "automationtesting": ("https://demo.automationtesting.in/Register.html",
                          ["[placeholder='First Name']", "[placeholder='Last Name']"]),
}
EXAMPLE = {"a": "Paper Moon", "b": "Silver Lake"}
ROWS = {1100: {"a": "Sea Glass", "b": "North Pier"}, 390: {"a": "Day Break", "b": "South Hill"}}


def run(browser, heldout, out, extra=False):
    destinations = EXTRA if extra else NEW if heldout else OLD
    report = dict(engine=browser.version,
                  learner_sha256=sha256(Path(__file__).with_name("transfer.py").read_bytes()).hexdigest(),
                  sources=OLD, destinations=destinations, example=EXAMPLE, rows=ROWS,
                  legacy_trace={}, workflows={}, errors=[], trials=[])
    for source, (url, selectors) in OLD.items():
        try:
            with offline(browser, url, 1100, selectors) as p:
                p.evaluate(RECORDER)
                report["workflows"][source] = teach(p, selectors, EXAMPLE)
                try:
                    learn(p.evaluate("onceActions"), EXAMPLE)
                    report["legacy_trace"][source] = True
                except ValueError:
                    report["legacy_trace"][source] = False
        except (Error, ValueError, RuntimeError) as exc:
            report["errors"].append(["teach", source, type(exc).__name__])
            print("teach", source, str(exc)[:140], flush=True)
    for dest, (url, selectors) in destinations.items():
        for width, row in ROWS.items():
            try:
                with offline(browser, url, width, selectors) as page:
                    expected = [page.locator(s).first for s in selectors]
                    for source, steps in report["workflows"].items():
                        inputs = page.locator("input[type=text],input:not([type]),textarea")
                        inputs.evaluate_all("els=>{window.onceBefore = els.map(e=>e.value)}")
                        count = transfer(page, steps, row)
                        changed = inputs.evaluate_all("""els=>{
                            const before = window.onceBefore
                            delete window.onceBefore
                            if (els.length !== before.length) throw Error("Form changed")
                            return els.filter((e,i)=>e.value !== before[i]).length
                        }""")
                        correct = [x.input_value() for x in expected] == list(row.values())
                        status = ("match" if correct and count == changed == 2 else
                                  "abstain" if not count and not changed else "miss")
                        report["trials"].append(dict(source=source, destination=dest, width=width,
                                                     changed=changed, status=status))
                        if status == "match" and source == "w3schools" and heldout and width == 1100:
                            for i, el in enumerate(expected):
                                el.screenshot(path=out / f"{dest}-{i}.png")
                        if count:
                            if not correct:
                                raise RuntimeError("Unexpected destination")
                            for x in expected:
                                x.fill("")
                                x.blur()
            except (Error, ValueError, RuntimeError) as exc:
                report["errors"].append(["replay", dest, width, type(exc).__name__])
                print("replay", dest, width, str(exc)[:140], flush=True)
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path(".local/transfer"))
    split = parser.add_mutually_exclusive_group()
    split.add_argument("--heldout", action="store_true")
    split.add_argument("--extra", action="store_true")
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        report = run(browser, args.heldout, args.out, args.extra)
        browser.close()
    name = "extra" if args.extra else "heldout" if args.heldout else "prior"
    (args.out / f"{name}.json").write_text(json.dumps(report, indent=2) + "\n")
    from collections import Counter
    print(report["legacy_trace"], Counter(t["status"] for t in report["trials"]), report["errors"])
    if report["errors"] or any(t["status"] == "miss" for t in report["trials"]):
        raise SystemExit(1)
