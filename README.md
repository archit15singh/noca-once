# NOCA Once

Teach a browser a form workflow once. Replay it with fresh data, even when the fields move.

I taught a poster studio to fill in a venue, opening time and title, preview the poster and approve it. The next screen swaps the panels, changes the field names in HTML and moves the time control to the top. The same five learned steps still work.

![Two browser replays, first Signal Night and then Low Tide on the rearranged page](evidence/replay.gif)

[Learned workflow](evidence/workflow.json) · [Browser runs](evidence/report.json) · [NOCA replay](evidence/noca.json) · [Final poster](evidence/poster.png)

## Try it

Use Python 3.11+ in the repository root. All posters are fictional and nothing goes to a printer.

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m playwright install chromium
python demo.py --manual --show --out .local/my-run
```

1. In the opened Chromium window, enter **Signal Night** for Event title, **West Hall** for Venue and **19:30** for Doors. Fill them in any order.
2. Click **Preview poster**, then **Approve print**. Leave the window open. The recorder stops on approval or after three minutes.
3. Watch a fresh browser make **Low Tide** on the changed layout. Press Enter in the terminal when done.
4. Inspect `.local/my-run/workflow.json`. To try different inputs, run the following.

```sh
echo '{"event":"Open House","place":"Studio 9","doors":"18:00"}' > .local/row.json
python demo.py --load .local/my-run/workflow.json --row .local/row.json --show
```

## What one demonstration teaches

The recorder listens for completed text edits and button clicks in the demo page. It matches demonstrated field values against the example object to infer variable slots. For example, entering **West Hall** in **Venue** produces this reusable step.

```json
{"role": "textbox", "name": "Venue", "slot": "place"}
```

The [learner](once.py) needs distinct example values. It preserves action order, substitutes new values and locates controls by exact role and accessible name. Playback stops on a missing or ambiguous target. It does not roll back earlier field edits. This is deterministic programming by demonstration. There is no model training, inference fee, screen video understanding or automatic discovery of loops and branches. Renamed visible labels and complex widgets are outside this experiment.

## Reproduce the evaluation

```sh
python -m unittest -v
python demo.py --out .local/check
python demo.py --load .local/check/workflow.json
python walkthrough.py  # optional, regenerates the GIF with ffmpeg
```

A scripted teacher demonstrates the workflow once in real Chromium. The browser recorder receives the same change and click events as in manual mode. The replay uses its output unchanged across the following cases. The GIF shows two replays with headers added for orientation and one frame per action.

| Test | Observed result |
| --- | --- |
| Original layout with three unseen rows | 3/3 approved |
| Reordered fields, new HTML names and swapped panels | 3/3 approved |
| Rearranged page at 420 px width | 3/3 approved |
| Duplicate or missing title control | 2/2 stopped before preview |
| NOCA standalone replay with a fourth new row | 1/1 approved |

The nine positive Playwright cases reuse three held-out rows. Each compares the poster title, venue and time, and final status against the requested values in the page DOM. A test also records a separate one-field signature form. This small controlled study says little about unrelated real sites. The committed reports use a scripted demonstration, with synthetic data throughout.

## Optional NVIDIA NOCA replay

[The second executor](noca.py) drives the [NOCA standalone browser controller](https://github.com/NVIDIA/NOCA/tree/main/controllers/browser_controller) on the same machine. Configure a dedicated disposable browser profile, TLS and token files following the upstream guide. With that service running on HTTPS localhost port 8001 and `NOCA_SERVICE_TLS_CA_FILE` and `NOCA_SERVICE_AUTH_TOKEN_FILE` exported, run:

```sh
python noca.py
```

Playwright records the demonstration. The NOCA adapter serves only the bundled studio on an ephemeral loopback port, opens the changed layout, re-resolves indexed controls from fresh controller state using the studio's explicit ARIA labels, issues text and click actions, checks the final poster text and closes the session. The [saved observation](evidence/noca.json) shows **Sea Glass** at **Riverside**. This exercises the controller's browser API, independently of the NOCA planner. This project is independent of NVIDIA.

## Privacy and scope

Use synthetic data only. The default CLI runs a bundled page in a fresh browser context, intercepting its requests locally. The recorder reads opted-in text fields with autocomplete off and button labels, skipping password inputs. It keeps raw example edits in page memory. Saved workflow labels, reports, screenshots and controller logs can still contain sensitive information. Keep custom runs under the ignored `.local/` directory. Only use trusted examples and workflows. The optional controller has its own profile, logging and network settings.

[MIT](LICENSE)
