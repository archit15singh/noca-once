"""Optional NOCA standalone browser-controller replay against the bundled studio."""
import json
import os
import re
import ssl
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from urllib.request import Request, urlopen

from once import ROOT, bind


class Studio(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path != "/studio":
            self.send_error(404)
            return
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.end_headers()
        self.wfile.write((ROOT / "studio.html").read_bytes())

    def log_message(self, *args):
        pass


def resolve(state, role, name):
    tag = "input" if role == "textbox" else "button"
    hits = []
    for index, attrs, caption in re.findall(
            rf"\[(\d+)\]<{tag}\b([^>]*)>(?:\n[ \t]+([^\n]+))?", state):
        if re.search(rf"\baria-label={re.escape(name)}(?= (?:\w+=|/))", attrs):
            hits.append(int(index))
    if len(hits) > 1:
        raise ValueError("Ambiguous control")
    return hits[0] if hits else None


def run(steps, row):
    context = ssl.create_default_context(cafile=os.environ["NOCA_SERVICE_TLS_CA_FILE"])
    token = Path(os.environ["NOCA_SERVICE_AUTH_TOKEN_FILE"]).read_text().strip()
    session = {}

    def call(route, **params):
        request = Request("https://localhost:8001/" + route,
                          json.dumps({**session, **params}).encode(),
                          {"Content-Type": "application/json", "Authorization": "Bearer " + token})
        with urlopen(request, context=context, timeout=45) as response:
            data = json.load(response)
        if data.get("success") is False:
            raise RuntimeError(route)
        return data

    with ThreadingHTTPServer(("127.0.0.1", 0), Studio) as server:
        Thread(target=server.serve_forever, daemon=True).start()
        url = f"http://127.0.0.1:{server.server_port}/studio#flip"
        session["session_id"] = call("session/initiate")["session_id"]
        try:
            call("navigation/go_to_url", url=url)
            for role, name, value in bind(steps, row):
                for _ in range(10):
                    state = call("state/get_current_state")["result"]
                    if state["url"] == url:
                        index = resolve(state["interactive_elements"], role, name)
                        if index is not None:
                            break
                    time.sleep(0.2)
                else:
                    raise RuntimeError("Cannot resolve " + name)
                if role == "textbox":
                    call("interaction/input_text", index=index, text=value)
                else:
                    call("interaction/click_element", index=index)
            for _ in range(10):
                result = call("state/get_current_state")["result"]["interactive_elements"]
                if "Print approved" in str(result):
                    return result
                time.sleep(0.2)
            raise RuntimeError("Approval was not observed")
        finally:
            server.shutdown()
            call("session/cleanup")


if __name__ == "__main__":
    from once import demonstrate
    row = dict(event="Sea Glass", place="Riverside", doors="09:45")
    steps = demonstrate()
    state = run(steps, row)
    if not all(s in state for s in ("Sea Glass", "Riverside · 09:45", "Print approved")):
        raise RuntimeError("Incorrect final poster")
    print(json.dumps(dict(engine="NOCA standalone browser controller", layout="flip",
                          row=row, steps=steps, observation=state, passed=True), indent=2))
