"""Verify coverage and generate a visual summary from the saved field captures."""
import json
from hashlib import sha256
from itertools import product
from pathlib import Path
from base64 import b64encode

from playwright.sync_api import sync_playwright

from matrix import OLD, NEW, EXTRA, ROWS

ROOT = Path(__file__).parent
OUT = ROOT / "evidence" / "transfer"


def check(file, destinations):
    data = json.loads((OUT / file).read_text())
    assert sha256((ROOT / "transfer.py").read_bytes()).hexdigest() == data["learner_sha256"]
    assert not data["errors"]
    assert set(data["workflows"]) == set(OLD)
    expected = set(product(OLD, destinations, ROWS))
    results = {}
    for trial in data["trials"]:
        key = (trial["source"], trial["destination"], trial["width"])
        expected.remove(key)
        assert (trial["status"], trial["changed"]) in {("match", 2), ("abstain", 0)}
        results[key] = trial["status"]
    assert not expected
    return results


def capture(site, index):
    encoded = b64encode((OUT / f"{site}-{index}.png").read_bytes()).decode()
    return f'<img alt="Captured field" src="data:image/png;base64,{encoded}">'


if __name__ == "__main__":
    prior = check("prior.json", OLD)
    fresh = check("heldout.json", NEW)
    extra = check("extra.json", EXTRA)
    rows = ""
    for source, label in zip(OLD, ("Selenium", "httpbin", "W3Schools", "DemoQA text", "WebdriverU")):
        rows += f"<tr><td>{label}</td>"
        for dest in NEW:
            n = sum(fresh[source, dest, w] == "match" for w in ROWS)
            rows += f"<td class='n{n}'>{str(n) + ' / 2' if n else '—'}</td>"
        rows += "</tr>"
    for dest in ("bootstrap", "practice"):
        assert fresh["w3schools", dest, 1100] == "match"
    html = """
    <style>
    body{margin:42px;background:#f8f5ef;color:#173f32;font:18px system-ui}
    h1{letter-spacing:-2px;font-size:40px;margin:.3em 0 .8em}
    small{font:15px monospace;text-transform:uppercase;letter-spacing:1.3px}
    table{width:100%;border-spacing:4px;font-variant-numeric:tabular-nums}
    td,th{width:25%;text-align:center;padding:10px}
    tr>*:first-child{text-align:left;font-weight:620}
    .n0{background:#e8e6df;color:#67695f}
    .n2{background:#1b4d3d;color:#fff;font-weight:bold}
    section{display:grid;grid-template-columns:1fr 1fr;gap:20px}
    article{padding:21px 24px;background:#ded9fa;border-radius:12px;display:grid;gap:10px}
    img{max-width:100%}p{margin:18px 0 26px}
    </style>
    <small>NOCA Once &nbsp; / &nbsp; Browser replay &nbsp; / &nbsp; Held-out pages</small>
    <h1>One example from each of five forms</h1>
    <table><tr><th>Teach on ↓</th><th>Bootstrap</th><th>DemoQA practice</th><th>Test Automation</th></tr>
    """ + rows + """
    </table><p>Each cell covers two screen widths. A dash means no edits on either run.</p>
    <section>""" + "".join(
        f"<article><small>W3Schools → {label}</small>{capture(site,0)}{capture(site,1)}</article>"
        for site, label in (("bootstrap", "Bootstrap"), ("practice", "DemoQA practice"))
    ) + "</section><p>Captured fields from desktop runs. All inputs were synthetic and typed offline.</p>"
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        page = browser.new_page(viewport={"width": 980, "height": 710})
        page.set_content(html)
        page.screenshot(path=str(OUT / "matrix.png"), full_page=True)
        browser.close()
    print(f"Checked {len(prior)} prior, {len(fresh)} held-out and {len(extra)} additional trials")
