"""Narrow, offline-only demonstration and transfer for two text fields."""
import re
from contextlib import contextmanager
from urllib.parse import urlsplit

from once import bind, learn


def canonical(label):
    key = re.sub("[^a-z0-9]", "", label.casefold())
    return {"givenname": "firstname", "familyname": "lastname",
            "surname": "lastname", "fname": "firstname", "lname": "lastname"}.get(key, key)


# Positive allowlist, including both field type and meaning. Reject conflicting hints.
ALLOWED = {"firstname", "lastname", "textinput", "textarea", "customername",
           "deliveryinstructions", "fullname", "currentaddress"}
DANGEROUS = re.compile(r"pass(word|code)?|secret|auth|otp|credit|card|cc-|cvv|token|e-?mail|phone|tel\b|social.?security", re.I)

META = """el => ({
    type: el.type,
    labels: [el.getAttribute('aria-label'), el.labels?.[0]?.innerText, el.placeholder],
    hints: [el.autocomplete, el.name, el.id]
})"""


def meaning(meta):
    if meta["type"] not in ("text", "textarea"):
        return None
    raw = [s for s in meta["labels"] + meta["hints"] if s]
    if any(DANGEROUS.search(label) for label in raw):
        return None
    known = {canonical(label) for label in raw} & ALLOWED
    # Raw HTML names/IDs can disqualify a control but cannot authorize edits.
    supported = {canonical(s) for s in meta["labels"] + meta["hints"][:1] if s} & ALLOWED
    return known.pop() if len(known) == 1 and supported == known else None


@contextmanager
def offline(browser, url, width, selectors):
    """Fetch an anonymous page, cut the network, then allow synthetic input."""
    ctx = browser.new_context(service_workers="block", accept_downloads=False,
                              viewport={"width": width, "height": 860})
    page = ctx.new_page()
    page.set_default_timeout(3500)
    host = urlsplit(url).hostname
    locked = False

    def guard(route):
        r = route.request
        if (not locked and r.method == "GET" and r.resource_type in
                ("document", "stylesheet", "script") and r.frame == page.main_frame
                and urlsplit(r.url).hostname == host and r.url.startswith("https://")):
            route.continue_()
        else:
            route.abort()

    ctx.route("**/*", guard)
    ctx.route_web_socket("**/*", lambda ws: ws.close())
    ctx.add_init_script("""document.addEventListener('submit',e=>e.preventDefault(),true);
        HTMLFormElement.prototype.submit = () => {};
        HTMLFormElement.prototype.requestSubmit = () => {};""")
    try:
        response = page.goto(url, wait_until="domcontentloaded", timeout=17000)
        if not response or not response.ok or urlsplit(page.url).hostname != host:
            raise RuntimeError("Page unavailable")
        for selector in selectors:
            page.locator(selector).first.wait_for(state="visible")
        locked = True
        ctx.set_offline(True)
        page.evaluate("window.stop()")
        if page.evaluate("navigator.onLine"):
            raise RuntimeError("Browser still online")
        yield page
    finally:
        ctx.close()


def teach(page, selectors, row):
    actions = []
    for selector, value in zip(selectors, row.values(), strict=True):
        el = page.locator(selector).first
        name = meaning(el.evaluate(META))
        if not name or page.evaluate("navigator.onLine"):
            raise ValueError("Unsupported teaching field")
        el.evaluate("""e => e.addEventListener("change", () => {
            e.dataset.onceDemo = e.value
        }, {once:true})""")
        el.fill(value)
        el.blur()
        actions.append(dict(role="textbox", name=name, value=el.get_attribute("data-once-demo")))
        el.evaluate("e => delete e.dataset.onceDemo")
    return learn(actions, row)


def plan(page, steps, row):
    """Find unambiguous controls for the entire workflow before the first edit."""
    pool = {}
    for el in page.locator("input[type=text],input:not([type]),textarea").all():
        if el.is_visible() and el.is_editable():
            name = meaning(el.evaluate(META))
            if name:
                pool.setdefault(name, []).append(el)
    jobs = []
    for role, name, value in bind(steps, row):
        matches = pool.get(name, [])
        if role != "textbox" or len(matches) != 1 or not value:
            return []
        jobs.append((matches[0], name, value))
    if len(set(s[1] for s in jobs)) != len(jobs):
        return []
    return jobs


def transfer(page, steps, row):
    jobs = plan(page, steps, row)
    for el, name, value in jobs:
        if page.evaluate("navigator.onLine") or meaning(el.evaluate(META)) != name:
            raise ValueError("Field or network changed")
        el.fill(value)
        el.blur()
    return len(jobs)
