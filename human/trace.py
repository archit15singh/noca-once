"""Read one public MiniWoB++ recording and reduce observed actions to slots."""
import gzip
import hashlib
import json
from pathlib import Path
from urllib.request import urlopen

ROOT = Path(__file__).parent
URL = ("https://raw.githubusercontent.com/stanfordnlp/miniwob-plusplus-demos/"
       "6506e1a444f32af99c487bd59be5b925476d9108/clean-demos/email-inbox-nl-turk/"
       "email-inbox-nl-turk_323Q6SJS8JAA5TITIXAJOB47KPNFHR_d3.json.gz")
HASH = "f0d20ccb612ecbf238de0e02462cfb12ec3cd4a60957517557e6c1dd1ed05ba9"


def walk(node):
    yield node
    for child in node.get("children", []):
        yield from walk(child)


def extract(raw):
    if hashlib.sha256(raw).hexdigest() != HASH:
        raise ValueError("Unexpected demonstration")
    doc = json.loads(gzip.decompress(raw))
    fields = doc["fields"]
    if doc["rawReward"] != 1:
        raise ValueError("Unsuccessful demonstration")
    steps = []
    for i, state in enumerate(doc["states"]):
        a = state["action"] or {}
        if a.get("timing") != 1 or a["type"] != "click":
            continue
        nodes = list(walk(state["dom"]))
        hit = [n for n in nodes if n["left"] <= a["x"] < n["left"]+n["width"]
               and n["top"] <= a["y"] < n["top"]+n["height"]]
        step = {"state": i, "xy": [a["x"], a["y"]]}
        for node in reversed(hit):
            if node.get("classes") == "email-thread":
                senders = [x["text"] for x in walk(node) if x.get("classes") == "email-sender"]
                if senders != [fields["by"]]:
                    raise ValueError("Sender does not match example")
                step.update(op="open", slot="by")
                break
            if node.get("classes") == "email-reply":
                step.update(op="reply")
                break
            if node.get("id") == "reply-text":
                step.update(op="fill", slot="message")
                break
            if node.get("id") == "send-reply":
                if [n.get("value") for n in nodes if n.get("id") == "reply-text"] != [fields["message"]]:
                    raise ValueError("Body does not match example")
                step.update(op="send")
                break
        if "op" not in step:
            raise ValueError("Unknown click")
        steps.append(step)
    return dict(source=URL, sha256=HASH, states=len(doc["states"]), steps=steps)


if __name__ == "__main__":
    with urlopen(URL, timeout=35) as response:
        print(json.dumps(extract(response.read()), indent=2))
