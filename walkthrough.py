"""Optional animated walkthrough made from browser screenshots. Requires ffmpeg."""
from pathlib import Path
import subprocess
import tempfile

from demo import ROWS
from once import SAMPLE, demonstrate, replay, studio


def main():
    steps = demonstrate()
    with tempfile.TemporaryDirectory() as directory:
        count = 0

        def frame(page):
            nonlocal count
            page.screenshot(path=str(Path(directory) / f"{count:02}.png"))
            count += 1

        for mode, row, label in [("standard", SAMPLE, "01  /  Example replay"),
                                 ("flip", ROWS[0], "02  /  New inputs + new layout")]:
            with studio(mode) as page:
                page.locator("header small").evaluate("(e,x) => e.textContent=x", label)
                frame(page)
                replay(page, steps, row, frame)
                frame(page)
        subprocess.run([
            "ffmpeg", "-loglevel", "error", "-y", "-framerate", "1",
            "-i", f"{directory}/%02d.png",
            "-filter_complex", "scale=770:-1,split[a][b];[a]palettegen[p];[b][p]paletteuse",
            "-loop", "0", "evidence/replay.gif"
        ], check=True)


if __name__ == "__main__":
    main()
