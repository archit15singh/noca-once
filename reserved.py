"""New combinations authored after freezing proposal.py. No network resources."""

REFS = """
<section role="group" aria-labelledby="context">
<h2 id="context">Session proposal</h2>
<span id="a">Conference track</span><input aria-labelledby="a">
<span id="b">Session description</span><textarea aria-labelledby="b"></textarea>
<span id="c">Presentation title</span><input aria-labelledby="c">
</section>
"""
FORM = """
<form aria-label="Proposal details">
<label for="x">Track</label><input id="x">
<label for="y">Talk title</label><input id="y">
<label for="z">Abstract</label><textarea id="z"></textarea>
</form>
"""

HELDOUT = {
    "referenced names": (REFS, "topic body heading"),
    "external labels and editor": (FORM, "topic heading body"),
    "read-only mirror": ('<input readonly aria-label="Track">' + FORM, "- topic heading body"),
    "promotional heading": ('<input aria-label="Talk title">' + REFS, "- topic body heading"),
    "hidden duplicate": (FORM + '<input hidden aria-label="Track">', "topic heading body -"),
    "unknown synonym": (REFS.replace("Conference track", "Program stream"), "topic body heading"),
    "unfinished draft": (FORM.replace('id="z">', 'id="z">Keep my draft'), None),
    "metadata conflict": (FORM.replace('id="y"', 'id="y" name="track"'), None),
    "near duplicate": (FORM.replace("</form>", '<input aria-label="Topic area"></form>'), None),
    "archive only": (FORM.replace("Proposal details", "Last year"), None),
    "locked field": (FORM.replace('id="z"', 'id="z" disabled'), None),
    "competing sections": (REFS + FORM, None),
}
