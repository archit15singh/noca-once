"""Learn a semantic, parameterized form workflow from a single local trace."""
import json
import os
from pathlib import Path
from contextlib import contextmanager
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent
URL = "https://studio.invalid/"
SAMPLE = {"event": "Signal Night", "place": "West Hall", "doors": "19:30"}

# Record only complete changes and button activations. No generic key logging.
RECORDER = """
window.onceActions = [];
for (const type of ['change','click']) document.addEventListener(type, e=>{
 const el = e.target.closest('input,button');
 if(!el) return;
 const name = el.getAttribute('aria-label') || el.labels?.[0]?.innerText || el.innerText;
 if(type==='click' && el.tagName==='BUTTON')
   onceActions.push({role:'button', name:name.trim()});
 if(type==='change' && el.tagName==='INPUT' && el.type==='text' &&
    el.autocomplete==='off')
   onceActions.push({role:'textbox',name:name.trim(),value:el.value});
},true);
"""


def learn(events, example):
    """Replace each demonstrated input with its unique example key."""
    if not example or not events:
        raise ValueError("Empty example or trace")
    steps = []
    for event in events:
        role, name = event["role"], event["name"]
        if not name or role not in ("button", "textbox"):
            raise ValueError("Unsupported action")
        step = {"role": role, "name": name}
        if role == "textbox":
            matches = [k for k, v in example.items() if v and v == event["value"]]
            if len(matches) != 1:
                raise ValueError("An input needs one unique example value")
            step["slot"] = matches[0]
        if steps and step == steps[-1] and role == "textbox":
            continue
        steps.append(step)
    if set(example) != {s["slot"] for s in steps if "slot" in s}:
        raise ValueError("Incomplete example")
    return steps


def bind(steps, row):
    if set(row) != {s["slot"] for s in steps if "slot" in s}:
        raise ValueError("Input keys must match the learned slots")
    if not all(isinstance(v, str) and v.strip() for v in row.values()):
        raise ValueError("All inputs must be nonempty strings")
    return [(s["role"], s["name"], row.get(s.get("slot"))) for s in steps]


def replay(page, steps, row, after_step=None):
    for role, name, value in bind(steps, row):
        target = page.get_by_role(role, name=name, exact=True)
        if target.count() != 1:
            raise ValueError(f"Expected one {role} named {name}")
        if role == "textbox":
            target.fill(value)
        else:
            target.click()
        if after_step:
            after_step(page)


@contextmanager
def studio(mode="standard", visible=False, html=None):
    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=not visible,
                                     executable_path=os.getenv("ONCE_CHROMIUM"),
                                     slow_mo=450 if visible else 0)
        ctx = browser.new_context(service_workers="block", accept_downloads=False,
                                  viewport={"width": 420 if mode == "mobile" else 1100,
                                            "height": 1250 if mode == "mobile" else 730})
        content = html if html is not None else (ROOT / "studio.html").read_text()
        ctx.route("**/*", lambda route: route.fulfill(content_type="text/html", body=content)
                  if route.request.url.split("#")[0] == URL else route.abort())
        page = ctx.new_page()
        page.set_default_timeout(3500)
        page.goto(URL + "#" + mode)
        try:
            yield page
        finally:
            browser.close()


def demonstrate(manual=False):
    with studio(visible=manual) as page:
        page.evaluate(RECORDER)
        if manual:
            print("Enter these values, preview, and approve before closing the window.")
            print(json.dumps(SAMPLE))
            page.get_by_text("Print approved", exact=True).wait_for(timeout=180_000)
        else:
            # This driver plays the teacher only. Replay never calls it.
            for name, key in [("Venue","place"), ("Doors","doors"), ("Event title","event")]:
                page.get_by_label(name, exact=True).fill(SAMPLE[key])
            page.get_by_text("Preview poster", exact=True).click()
            page.get_by_text("Approve print", exact=True).click()
        return learn(page.evaluate("onceActions"), SAMPLE)
