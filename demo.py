"""Record, replay, and check the rendered result on held-out inputs."""
import argparse
import json
from pathlib import Path

from once import demonstrate, replay, studio

ROWS = [
    {"event": "Low Tide", "place": "Pier 3", "doors": "21:00"},
    {"event": "Field Notes", "place": "Room A & B", "doors": "09:15"},
    {"event": "Café 42", "place": "Galería Sur", "doors": "17:45"},
]


def evaluate(steps, mode, row, visible=False, image=None):
    with studio(mode, visible) as page:
        version = page.context.browser.version
        refusal = mode in ("duplicate", "missing")
        try:
            replay(page, steps, row)
        except ValueError as exc:
            if not refusal or str(exc) != "Expected one textbox named Event title":
                raise
            outcome = page.locator("output").inner_text()
            if outcome != "Draft":
                raise RuntimeError("Ambiguous form was submitted")
            return dict(layout=mode, browser=version, result="stopped", reason=str(exc),
                        status=outcome, passed=True)
        actual = [page.locator(selector).text_content()
                  for selector in ("strong", "#details", "output")]
        expected = [row["event"], f"{row['place']} · {row['doors']}", "Print approved"]
        if refusal or actual != expected:
            raise RuntimeError(f"{mode}: rendered poster differs from expected output")
        if image:
            page.screenshot(path=str(image), full_page=True)
        if visible:
            input("Inspect your new poster, then press Enter to close. ")
        return dict(layout=mode, browser=version, input=row, rendered=actual, passed=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manual", action="store_true", help="Teach in visible Chromium")
    parser.add_argument("--show", action="store_true", help="Watch one held-out replay")
    parser.add_argument("--load", type=Path, help="Read a previously learned JSON workflow")
    parser.add_argument("--row", type=Path, help="Replay one JSON object with event/place/doors")
    parser.add_argument("--out", type=Path, help="Write workflow, report and preview")
    args = parser.parse_args()
    if args.manual and args.load:
        parser.error("Use either --manual or --load")
    steps = json.loads(args.load.read_text()) if args.load else demonstrate(args.manual)
    if args.out:
        args.out.mkdir(parents=True, exist_ok=True)
        (args.out / "workflow.json").write_text(json.dumps(steps, indent=2) + "\n")
    picture = args.out / "poster.png" if args.out else None
    if args.show or args.row:
        row = json.loads(args.row.read_text()) if args.row else ROWS[0]
        results = [evaluate(steps, "flip", row, args.show, picture)]
    else:
        results = [evaluate(steps, mode, row, image=picture if mode == "flip" and i == 0 else None)
                   for mode in ("standard", "flip", "mobile")
                   for i, row in enumerate(ROWS)]
        results.extend(evaluate(steps, mode, ROWS[0]) for mode in ("duplicate", "missing"))
    report = dict(engine="Playwright Chromium",
                  source="file" if args.load else "manual" if args.manual else "scripted teacher",
                  runs=results)
    if args.out:
        (args.out / "report.json").write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n")
    print(f"{len(results)} checks passed")
    for result in results:
        print(result["layout"], result.get("rendered", result.get("reason")))


if __name__ == "__main__":
    main()
