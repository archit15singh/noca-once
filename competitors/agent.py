"""Record one TodoMVC React example, then resolve task actions against a fresh UI."""
import re

# Capture committed edits, never a stream of keystrokes. Only install on the
# disposable, synthetic source page. Task identities come from nearby labels.
RECORD = """
window.actions = [];
document.addEventListener('keydown', event => {
    const el = event.target;
    if (event.key !== 'Enter' || !el.matches('input[type=text]')) return;
    const item = el.closest('li');
    const action = {op: item ? 'rename' : 'create', value: el.value};
    if (item) {
        action.target = item.querySelector('label').textContent;
        action.index = Array.from(item.parentNode.children).indexOf(item);
    }
    actions.push(action);
}, true);
document.addEventListener('click', event => {
    const item = event.target.closest('li');
    if (!item) return;
    if (event.target.matches('input[type=checkbox]') && event.target.checked)
        actions.push({op:'complete', target:item.querySelector('label').textContent,
            index:Array.from(item.parentNode.children).indexOf(item)});
    const link = event.target.closest('a');
    if (link) actions.push({op:'filter', name:link.textContent});
}, true);
"""


def compile_trace(events, example):
    lookup = {v: k for k, v in example.items()}
    if len(lookup) != len(example):
        raise ValueError("Ambiguous example")
    steps = []
    for event in events:
        step = event.copy()
        for field in ("target", "value"):
            if field in step:
                step[field] = lookup[step[field]]
        steps.append(step)
    if {s.get("value") for s in steps if "value" in s} != set(example):
        raise ValueError("Incomplete example")
    return steps


def items(page):
    return page.locator("li").filter(has=page.get_by_role("checkbox"))


def add(page, title):
    box = page.get_by_role("textbox")
    box.fill(title)
    box.press("Enter")


def teach(page, example, frame):
    page.evaluate(RECORD)
    frame("Start with a blank list")
    for key in ("later", "draft"):
        add(page, example[key])
        frame("Add " + example[key])
    page.get_by_text(example["draft"], exact=True).dblclick()
    editor = page.locator("li").get_by_role("textbox")
    editor.fill(example["final"])
    editor.press("Enter")
    frame("Rename the second task")
    items(page).last.get_by_role("checkbox").click()
    frame("Complete the renamed task")
    for name in ("Completed", "Active", "All"):
        page.get_by_role("link", name=name, exact=True).click()
        frame("Show " + name.lower())
    return compile_trace(page.evaluate("actions"), example)


def resolve(page, step, row, indexed):
    pool = items(page)
    if indexed:
        return pool.nth(step["index"])
    matches = pool.filter(has=page.get_by_text(row[step["target"]], exact=True))
    if matches.count() != 1:
        raise ValueError("Task not unique")
    return matches


def apply(page, step, row, indexed=False):
    op = step["op"]
    if op == "create":
        add(page, row[step["value"]])
    elif op in ("rename", "complete"):
        task = resolve(page, step, row, indexed)
        if op == "rename":
            edit = task.get_by_role("button", name=re.compile("^Edit "))
            if edit.count() == 1:
                edit.click()
            else:
                task.locator("label").dblclick()
            editor = page.locator("li").get_by_role("textbox")
            editor.fill(row[step["value"]])
            editor.press("Enter")
        else:
            box = task.get_by_role("checkbox")
            if box.is_checked():
                raise ValueError("Task already checked")
            if box.evaluate("e => e.labels.length"):
                task.locator("label").click()
            else:
                box.click()
    elif op == "filter":
        name = step["name"]
        page.get_by_role("link", name=name, exact=True).or_(
            page.get_by_role("button", name=f"Show {name} tasks", exact=True)).click()
    else:
        raise ValueError("Unknown operation")


def admissible(page, steps, row):
    slots = {s["value"] for s in steps if "value" in s}
    if set(row) != slots or len(set(row.values())) != len(row):
        return False
    current = items(page).locator("label").all_text_contents()
    return all(v and v.strip() == v and v not in current for v in row.values())
