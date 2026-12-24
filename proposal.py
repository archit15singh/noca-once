"""Plan a talk proposal edit on a trusted, disconnected page."""
from collections import defaultdict

from once import bind
from transfer import DANGEROUS, canonical

# The vocabulary is supplied by the developer. Only slot bindings and edit order
# come from the example. Exact, normalized aliases avoid fuzzy matches on other text.
VOCAB = {
    "title": ("Talk title", "Session title", "Presentation title"),
    "abstract": ("Abstract", "Talk summary", "Session description"),
    "track": ("Track", "Topic area", "Conference track"),
}
LABELS = {canonical(label): slot for slot, names in VOCAB.items() for label in names}
GROUPS = {"talkproposal", "proposaldetails", "sessionproposal"}

META = r"""el => {
  const group = el.closest('fieldset, [role=group], form');
  const refs = node => (node?.getAttribute('aria-labelledby') || '').split(/\s+/)
    .map(id => document.getElementById(id)?.innerText || '').join(' ').trim();
  return {
    scope: group ? Array.from(document.querySelectorAll('fieldset,[role=group],form')).indexOf(group) : -1,
    headings: [group?.getAttribute('aria-label'), refs(group), group?.querySelector(':scope > legend')?.innerText],
    labels: [el.getAttribute('aria-label'), refs(el), ...Array.from(el.labels || [], x=>x.innerText)],
    hints: [el.name, el.id, el.placeholder, el.autocomplete],
    blank: el.value === '', type: el.type
  }
}"""


def classify(meta):
    headings = {canonical(s) for s in meta["headings"] if s}
    if headings - GROUPS or meta["type"] not in ("text", "textarea"):
        return None
    raw = [s for s in meta["labels"] if s]
    hints = [s for s in meta["hints"] if s]
    if any(DANGEROUS.search(s) for s in raw + hints):
        return None
    labels = {LABELS.get(canonical(s)) for s in raw}
    known = {LABELS[canonical(s)] for s in hints if canonical(s) in LABELS}
    if len(labels) == 1 and None not in labels and known <= labels:
        return labels.pop()
    return None


def plan(page, steps, row):
    """Only edit one complete, unambiguous group. Leave existing drafts alone."""
    jobs = []
    for role, name, value in bind(steps, row):
        key = LABELS.get(canonical(name))
        if role != "textbox" or not key:
            return []
        jobs.append((key, value))
    if sorted(key for key, _ in jobs) != sorted(VOCAB):
        return []
    groups = defaultdict(lambda: defaultdict(list))
    for el in page.locator("input,textarea").all():
        if not el.is_visible() or not el.is_editable():
            continue
        meta = el.evaluate(META)
        key = classify(meta)
        if key:
            groups[meta["scope"]][key].append((el, meta["blank"]))
    candidates = [fields for fields in groups.values() if fields.keys() == VOCAB.keys()]
    if len(candidates) != 1:
        return []
    fields = candidates[0]
    if any(len(matches) != 1 or not matches[0][1] for matches in fields.values()):
        return []
    return [(fields[key][0][0], key, value) for key, value in jobs]


def fill(page, steps, row):
    jobs = plan(page, steps, row)
    for el, key, value in jobs:
        meta = el.evaluate(META)
        if page.evaluate("navigator.onLine") or classify(meta) != key or not meta["blank"]:
            raise ValueError("Destination changed")
        el.fill(value)
        el.blur()
    return len(jobs)
