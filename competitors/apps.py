"""Serve upstream builds from disk inside isolated Chromium contexts."""
from contextlib import contextmanager
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1] / ".local"
APPS = {"react": ROOT / "todomvc/examples/react/dist",
        "vue": ROOT / "todomvc/examples/vue/dist",
        "mdn": ROOT / "mdn/dist"}


@contextmanager
def app(browser, name, width):
    root = APPS[name].resolve()
    if not (root / "index.html").exists():
        raise FileNotFoundError("Run sh competitors/setup.sh first")
    ctx = browser.new_context(viewport={"width": width, "height": 1250},
                              service_workers="block", accept_downloads=False)
    origin = f"https://{name}.invalid/"

    def local(route):
        request = route.request
        path = (root / (urlsplit(request.url).path.lstrip("/") or "index.html")).resolve()
        if (request.url.startswith(origin) and request.method == "GET"
                and root in path.parents and path.is_file()):
            route.fulfill(path=path)
        else:
            route.abort()

    ctx.route("**/*", local)
    ctx.route_web_socket("**/*", lambda ws: ws.close())
    ctx.set_offline(True)
    try:
        page = ctx.new_page()
        page.set_default_timeout(1600)
        page.goto(origin)
        page.get_by_role("textbox").wait_for()
        if page.evaluate("navigator.onLine"):
            raise RuntimeError("Expected offline context")
        yield page
    finally:
        ctx.close()
