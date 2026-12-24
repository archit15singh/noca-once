"""Pair captured source and destination frames by workflow step."""
from base64 import b64encode
from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess

NOTES = [
    ("One example, two apps", "The destination already has three tasks."),
    ("Add the first task", "Write credits  →  Print maps"),
    ("Add the second task", "Rough cut  →  Venue"),
    ("Rename the new task", "Double-click on the left. Edit button on the right."),
    ("Check off the renamed task", "Row 2 on the left. Row 5 on the right."),
    ("Show completed", "Eat was already done. Book venue just joined it."),
    ("Show active", "Sleep and Repeat are still on the list."),
    ("Show all", "Seven actions. All three existing tasks preserved."),
]


def render(browser, frames, output):
    page = browser.new_page(viewport={"width": 1080, "height": 940})
    page.context.set_offline(True)
    with TemporaryDirectory() as folder:
        for i, ((title, note), left, right) in enumerate(zip(NOTES, frames["react"], frames["mdn"], strict=True)):
            a, b = (b64encode(src).decode() for src in (left, right))
            page.set_content(f"""
            <style>
            body{{margin:0;background:#132e30;color:#f8f6e8;font:22px system-ui}}
            main{{display:grid;grid-template-columns:550px 460px;gap:22px;margin:24px}}
            small{{display:block;font:600 18px monospace;letter-spacing:1px;margin:10px 0 18px;color:#acf3d5}}
            img{{width:100%;display:block;border-radius:12px}}
            aside{{height:465px;overflow:hidden;border-radius:12px}}
            article{{margin-top:24px;padding:27px;background:#f7db95;color:#193135;border-radius:12px;height:225px}}
            h1{{font-size:36px;line-height:1.1;letter-spacing:-1px;margin:.4em 0}}
            b{{font:600 17px monospace;letter-spacing:1px}}
            p{{line-height:1.4;margin:8px 0}}
            </style>
            <main><section><small>01  /  TEACH · TODOMVC REACT</small>
            <aside><img src="data:image/png;base64,{a}"></aside>
            <article><b>NOCA ONCE &nbsp; / &nbsp; STEP {i} OF 7</b>
            <h1>{title}</h1><p>{note}</p></article></section>
            <section><small>02  /  REPLAY · MDN TODOMATIC</small>
            <img src="data:image/png;base64,{b}"></section></main>
            """)
            page.screenshot(path=Path(folder) / f"{i:02}.png")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", "2/3",
                        "-i", f"{folder}/%02d.png", "-filter_complex",
                        "split[a][b];[a]palettegen[p];[b][p]paletteuse=dither=none",
                        "-loop", "0", str(output)], check=True)
    page.close()
