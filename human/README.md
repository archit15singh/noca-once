# One human reply, a different inbox

![A message arrives as the row is clicked. The replay checks the sender again and finds Reply under More actions.](demo.gif)

The [MiniWoB++ demonstration archive](https://github.com/stanfordnlp/miniwob-plusplus-demos/tree/6506e1a444f32af99c487bd59be5b925476d9108) identifies clean-demos as human recordings. [Trace extraction](trace.py) checks one pinned recording's digest and success flag, then hit-tests the four click events against their contemporary DOM snapshots. The clicked thread's sender and final textarea value must match the example slots. The [reduced trace](trace.json) contains state numbers, coordinates and actions. Raw recordings stay out of this repo.

The animation is a new browser replay with fictional content. The original demonstration is an event log, not footage. Both methods translate the same four actions to controls on a disconnected local page. The baseline locates the named sender and uses the original sequence. The second method checks the opened thread, reselects after list movement, looks under More actions and checks the recipient and draft before editing. Those recovery rules are hand-written. Send only appends to an in-memory log. No mailbox access.

| Reserved cases | Baseline | With recovery |
|---|---:|---:|
| Complete correct replies | 0/10 | 8/10 |
| Invalid destinations left untouched | 8/12 | 12/12 |
| Wrong or partial edits, all reserved trials | 6 | 0 |

Each of 11 new combinations ran with two inputs after the [policy freeze](https://github.com/archit15singh/noca-once/commit/0218590). Two valid cases used Respond in place of Reply and stopped. These are simulated variations. The eight development scenarios appear first in [the event report](report.json). A correct reply requires exactly one correct edit followed by one correct simulated send. Duplicate or missing senders, an existing draft and recipient changes require no edits.

Run from this directory with the parent environment active and Pillow installed.

```sh
python -m pip install 'pillow>=11,<14'
python trace.py | diff trace.json -
python evaluate.py > /tmp/once-human-results.json
diff report.json /tmp/once-human-results.json
python -m unittest
```

Only the first two commands need internet access. Running evaluate.py refreshes the animation.
