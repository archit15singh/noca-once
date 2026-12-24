# Can a list workflow move to a different app?

A scripted teacher creates two tasks, renames the second one, checks it off and switches through **Completed**, **Active** and **All**. The destination has different task names and may already contain work. A replay that renames row two changes **Sleep** in MDN TodoMatic. The reference to the task created in step two still points to **Venue**, now in row five.

![Matched browser screenshots of TodoMVC React teaching and MDN TodoMatic replay](evidence/transfer.gif)

These are two real open-source example projects running locally. [TodoMVC React and Vue](https://github.com/tastejs/todomvc/tree/ff43b02e59dfa604386bb382034b2cd07c2bcd8a/examples) implement the same design. [MDN TodoMatic](https://github.com/mdn/todo-react/tree/5318efde9e7c33403f067dac9c98f05d1123d7ee) has its own layout, starter tasks, edit buttons and filter controls. The GIF pairs screenshots taken after each action in separate Chromium runs. Captions and the cropped source view are presentation edits. Each pair stays visible for 1.5 seconds.

## Run from the repository root

Install the [Python and Chromium prerequisites](../README.md#try-it) first. The setup script needs Git, Node.js and npm, and downloads two pinned repositories. TodoMVC includes its built apps. MDN builds with its frozen lockfile using Yarn 1.22.22 and a local asset path. Everything stays under the ignored `.local/` directory except package manager caches.

```sh
sh competitors/setup.sh
python -m competitors.run
python -m competitors.run --heldout
python -m competitors.run --gif   # optional, requires ffmpeg
python -m unittest competitors.test_competitors -v
```

Setup needs internet access. The browser runs offline in a fresh context per trial. Playwright intercepts requests for synthetic origins and serves the local builds. No account, browser profile, external form submission or live server is involved. Only use the synthetic examples in these disposable apps. The indexed baseline can change the wrong task.

Compare `.local/competitors/` against the [saved development](evidence/dev.json) and [reserved](evidence/heldout.json) reports. The unit tests audit the published files without downloading upstream code.

## What transfers

The [source recorder](agent.py) listens for Enter commits, checkbox activations and filter link clicks in TodoMVC React. A demonstration starts each evaluation run. Matching the example values binds each command to a slot. The rename references the earlier draft. Completion references the renamed value. Both strategies use the resulting seven steps, fresh input strings and the same hand-written rules for edit buttons or double-clicks, checkbox labels and filter buttons or links.

- **Indexed** uses the recorded row number for rename and completion.
- **Bound** searches for the exact current task text within a list item containing a checkbox.

The [grader](run.py) checks the visible, ordered list of titles and checkbox states after **each** action. Any mismatch fails the run, even if later actions recover. The two strategies share a preflight check that declines collisions before any writes.

| Destination | Development indexed | Development bound | Reserved indexed | Reserved bound |
| --- | ---: | ---: | ---: | ---: |
| TodoMVC React, source app | 1/2 | 2/2 | 1/3 | 3/3 |
| MDN TodoMatic | 0/2 | 2/2 | 0/3 | 3/3 |
| TodoMVC Vue | — | — | 1/3 | 3/3 |
| Total completed | **1/4** | **4/4** | **2/9** | **9/9** |

The [recorder, executor and grader were frozen](https://github.com/archit15singh/noca-once/commit/8cdf06bad8c830a611fc01e7f35f2edb0a5284c0) before the [reserved cases](reserved.py). Each app got the same three valid inputs, with zero, two or three added starter tasks, including overlapping names and Unicode. A fourth case per app introduced a duplicate final title. Both strategies declined all three and preserved the original list. Those refusals are outside the completion totals.

The Vue source was inspected during planning. Its first browser run came after the freeze. This tests one task family on known app designs. The agent requires visible titles, supported controls and unique inputs. It cannot infer a new interaction type or guarantee recovery after partial edits. The grader measures in-page behavior, without testing persistence. This experiment uses Playwright. The NVIDIA NOCA controller experiment covers the poster studio separately.
