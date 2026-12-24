# NOCA Once

Teach a browser once. Replay the workflow with new data, even in another app.

## What if a message arrives mid-click?

[Watch a reply recover from an inbox reorder](human/demo.gif) · [Source trace, methods and results](human/README.md)

A recorded human interaction from MiniWoB++ supplies four actions. In a local inbox, a new message moves the intended row and Reply can move into a menu. With explicit recovery rules the replay completed 8/10 valid reserved cases and left 12/12 invalid cases untouched. The baseline completed 0/10 and left 8/12 invalid cases untouched. All messages are simulated.

## A task moves from row two to row five

I recorded seven actions in TodoMVC React. On MDN TodoMatic, replaying the recorded row number renamed an existing task called **Sleep**. Following the task created in the demonstration let the browser rename and complete the right one instead.

![TodoMVC React and TodoMatic running the same workflow with different tasks](competitors/evidence/transfer.gif)

Across three local open-source app builds, matching by task title completed **9/9** valid reserved runs. Matching by row completed **2/9**. Both skipped three title collisions. The recorder learns how actions refer to earlier inputs. The supported UI actions are hand-coded.

[Run the cross-app experiment and inspect the evidence](competitors/README.md)

## The poster studio

I taught a poster studio to fill in a venue, opening time and title, preview the poster and approve it. The next screen swaps the panels, changes the field names in HTML and moves the time control to the top. The same five learned steps still work.

![Two browser replays, first Signal Night and then Low Tide on the rearranged page](evidence/replay.gif)

[Learned workflow](evidence/workflow.json) · [Browser runs](evidence/report.json) · [NOCA replay](evidence/noca.json) · [Final poster](evidence/poster.png) · [Proposal challenge](#can-it-avoid-editing-an-old-draft) · [Cross-site results](#can-a-workflow-travel-between-websites)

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

## Can it avoid editing an old draft?

A conference page shows a past talk next to a new proposal. The old fields have exactly the labels from the demonstration. The new fields say **Session title**, **Talk summary** and **Topic area**. Exact replay fills the archive. The [grouped matcher](proposal.py) finds all three fields in the proposal section first, then fills only that section.

Both strategies replay the same three edits learned from one example per run. The matcher uses hand-written aliases and section names. The example supplies edit order and variable bindings. These are controlled local forms in offline Chromium, with synthetic values and no submit action.

| Set | Strategy | Valid forms completed | Invalid forms untouched | Wrong or partial edits across all trials |
| --- | --- | ---: | ---: | ---: |
| [Development](evidence/proposals/dev.json) | Original exact labels | 4/8 | 0/8 | 10 |
| Development | Grouped | 8/8 | 8/8 | 0 |
| [Reserved](evidence/proposals/heldout.json) | Original exact labels | 4/12 | 0/12 | 12 |
| Reserved | Grouped | 10/12 | 12/12 | 0 |

Each layout runs at 1100 and 390 pixels with different inputs. The grader compares every text control, including distractors and existing drafts. Invalid cases require zero changes. A correct refusal is separate from a completed task. The two grouped misses came from one unsupported synonym, **Program stream**. Dynamic page changes can still interrupt a sequence after earlier edits.

The [matcher was frozen](https://github.com/archit15singh/noca-once/commit/f721e69d417ca9ca49786c601aa18bfef30517d0) before [the reserved layouts](reserved.py) were written. On the first reserved run, the original strategy timed out on a disabled field. The grader now catches that timeout and scores any earlier edits. The matcher stayed unchanged.

```sh
python challenge.py
python challenge.py --heldout
```

## Can a workflow travel between websites?

In Chromium I loaded [W3Schools](https://www.w3schools.com/html/html_forms.asp), went offline and demonstrated filling first and last name once. The same two slots replayed on [Bootstrap checkout](https://getbootstrap.com/docs/5.3/examples/checkout/) and [DemoQA practice](https://demoqa.com/automation-practice-form) with new synthetic inputs. No forms were submitted.

![Five source forms tested against three new pages with live field captures](evidence/transfer/matrix.png)

| Chromium replay | Exact two-field matches | No edits | Wrong edits observed |
| --- | ---: | ---: | ---: |
| [Five familiar pages](evidence/transfer/prior.json), same page | 10/10 | 0 | 0 |
| Familiar pages, different websites | 4/40 | 36 | 0 |
| [Three held-out pages](evidence/transfer/heldout.json) | 8/30 | 22 | 0 |
| [Two additional demo pages](evidence/transfer/extra.json) | 8/20 | 12 | 0 |

The original local recorder captured **0/5** complete public-page traces because it required explicit autocomplete opt-out and skipped textareas. A narrow [offline adapter](transfer.py) captured **5/5**. It records changed fields from a scripted teacher, learns the example slots, and uses a fixed vocabulary of labels, placeholder text and autocomplete hints. It checks that every target is unique before editing. Raw HTML names alone produced ambiguity on W3Schools during development, so the final matcher uses them only to detect conflicts.

The [frozen matcher](https://github.com/archit15singh/noca-once/commit/8653431f4a9526131c7bf6bcb67e3f07f43bc872) was first tuned on the five familiar pages. We then tested previously unseen destination pages from Bootstrap, DemoQA and [Test Automation Practice](https://testautomationpractice.blogspot.com/). DemoQA also supplied a different training page. Each cell uses two input rows paired with 1100 and 390 pixel viewports. The two name demonstrations share the same schema and yield the same transfer behavior. All eight new matches are variations of that one task. Unrelated workflows, like a customer name and delivery instructions, did not transfer. Abstentions are reported separately and count as uncompleted tasks.

A later run used the unchanged matcher on [TutorialsPoint](https://www.tutorialspoint.com/selenium/practice/register.php) and [Automation Testing](https://demo.automationtesting.in/Register.html). Both have first and last name fields. Each accepted the two name workflows at both widths. All other workflows abstained. The [first attempt](evidence/transfer/extra-interrupted.json) lost three page loads to a Chromium network change. The table uses a complete rerun. A third candidate, [Techlistic](https://www.techlistic.com/p/selenium-practice-form.html), was unavailable during setup and excluded before testing.

The [evaluation script](matrix.py) uses site-specific selectors to teach, wait for page readiness and score both target values. The matcher receives no selectors from the destination. It looks only at visible editable text controls. The grader also counts changes among text inputs and textareas. This checks immediate field values, not form acceptance. These public-page tests use Playwright. The NOCA run below covers the local poster studio.

After installing the dependencies above, reproduce the study with:

```sh
python matrix.py --out .local/transfer
python matrix.py --heldout --out .local/transfer
python matrix.py --extra --out .local/transfer
python review.py
```

The matrix commands need internet access for the initial anonymous page loads. They allow same-host GET requests for documents, styles and scripts only, disable form submission, cut network access before synthetic input, and discard each browser context. Use the bundled public demo list only. Live sites may change. The offline review command checks the saved reports for complete trial coverage and matching learner hashes, then rebuilds the chart from the committed data and cropped field screenshots.

## Optional NVIDIA NOCA replay

[The second executor](noca.py) drives the [NOCA standalone browser controller](https://github.com/NVIDIA/NOCA/tree/main/controllers/browser_controller) on the same machine. Configure a dedicated disposable browser profile, TLS and token files following the upstream guide. With that service running on HTTPS localhost port 8001 and `NOCA_SERVICE_TLS_CA_FILE` and `NOCA_SERVICE_AUTH_TOKEN_FILE` exported, run:

```sh
python noca.py
```

Playwright records the demonstration. The NOCA adapter serves only the bundled studio on an ephemeral loopback port, opens the changed layout, re-resolves indexed controls from fresh controller state using the studio's explicit ARIA labels, issues text and click actions, checks the final poster text and closes the session. The [saved observation](evidence/noca.json) shows **Sea Glass** at **Riverside**. This exercises the controller's browser API, independently of the NOCA planner. This project is independent of NVIDIA.

## Privacy and scope

Use synthetic data only. The default CLI runs a bundled page in a fresh browser context, intercepting its requests locally. The recorder reads opted-in text fields with autocomplete off and button labels, skipping password inputs. It keeps raw example edits in page memory. Saved workflow labels, reports, screenshots and controller logs can still contain sensitive information. Keep custom runs under the ignored `.local/` directory. Only use trusted examples and workflows. The optional controller has its own profile, logging and network settings.

[MIT](LICENSE)
