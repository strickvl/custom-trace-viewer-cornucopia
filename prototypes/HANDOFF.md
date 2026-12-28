# Handoff: a calibration device for Kitaru (step marker prototypes)

Written 2026-12-28 for an agent or person picking this work up cold. It records the ideas discussed, what was decided, what was built, and what is still open.

## Where everything is

| Thing | Location |
| --- | --- |
| Repository | `strickvl/custom-trace-viewer-cornucopia` |
| Branch | `claude/eink-step-marker` (cut from `main` at `c37cb8a`) |
| Commit with the e-ink prototype | `061fa40` |
| Commit with the touch prototype | `8771627` |
| This file | added in the commit after `8771627` on the same branch |
| Pull request | none opened; do not open one unless asked |
| E-ink prototype source | `prototypes/eink-step-marker.html` |
| Touch prototype source (the one the user prefers) | `prototypes/touch-step-marker.html` |
| E-ink prototype, hosted | https://claude.ai/artifact/UxbvQQwDhi8TwZR5emNyhF (private to the owner) |
| Touch prototype, hosted | https://claude.ai/artifact/VYE83sPVC5fFr5LiMtLVPQ (private to the owner) |

Both prototypes are single self-contained HTML files. Open either in a browser; nothing needs to be built or served. They live in `prototypes/`, not `viewers/`, because Kitaru auto-discovers every file in `viewers/` as a trace viewer and these are not viewers.

Nothing was changed in `zenml-io/kitaru` or `zenml-io/zenml-frontend-monorepo`. Both were only read.

## Who this is for and why

The owner is on ZenML's marketing team. The goal is a showcase idea, something that demonstrates what Kitaru can do. It does not have to become a product feature. It should still be honest about what Kitaru does today.

## How the idea developed

1. **Starting question.** Could a hardware device (e-ink was the example) make trace annotation, trace analysis or evaluator calibration in Kitaru pleasant to do?
2. **Narrowed to calibration.** Calibration means a person marks a set of agent runs by hand, and those marks are compared with what an automatic checker (an evaluator) said, to see whether the checker can be trusted.
3. **Correction: calibration is not on `develop` yet.** It exists in an unmerged stack of pull requests (listed below).
4. **Correction from the owner: show the steps in between.** A first sketch showed only what the customer asked and what the agent answered. The owner was firm that this is not enough: conversations often have several turns, and failures usually happen in tool calls or other intermediate steps. Every later design shows the whole run step by step.
5. **Idea from the owner: use the marks to train a small model.** The device could be a labeling tool for tiny local classifiers, in the spirit of TypeSafe's "System 1" model jev, or the small models spaCy and Explosion advocate. This changed the design in three ways:
   - A mark teaches the checker; it does not only grade it.
   - The device should show the cases the checker is unsure about, because those marks teach the most. A few cases the checker is sure about are mixed in as spot checks.
   - The person marks one step of a run, not the whole run.
6. **E-ink device prototype built.** A screen, three keys and a knob. The owner liked it.
7. **Hardware options researched** (table below).
8. **Concern from the owner: three unlabeled keys are easy to mis-press.** Also, many people already own an iPad.
9. **Direction chosen: a touch web page.** A page served by Kitaru that you add to the iPad home screen, so it opens like an app. Possibly a ZenML Pro feature.
10. **Touch prototype built, kept minimal.** The owner said this is where they want to be.

## The interaction design (same in both prototypes)

- The screen asks one question: is this step right, given what came before?
- It shows one run as a list of steps: customer messages, tool calls with what was sent and what came back, and agent replies. Failed tool calls are tagged.
- One step is marked "Judge this". Steps after it are hidden until the person answers, so they judge without hindsight. (The e-ink prototype has a switch to turn this off for comparison.)
- Any step can be opened to see it in full, including the agent's stated reasoning.
- The answers are Right, Wrong and Skip.
- After answering, the screen shows the checker's score (its probability that the step is right), reveals the later steps, and offers Undo and Next. If the answer was Wrong, the person can pick a reason: wrong tool, wrong inputs, ignored an earlier result, broke a rule, said something untrue.
- The checker counts as "sure" at 80% or above, or 20% or below. Between those it counts as "unsure". These numbers mirror the jev-based judge in Kitaru's TypeSafe evaluator plugin, which holds back answers between 0.2 and 0.8.
- At the end, a table sets the person's answers against the checker's three states and picks out "confident misses": steps where the checker was sure and the person disagreed.

Differences: the e-ink version has no touch on the screen, key labels printed on the screen above three blank keys, a knob for moving and opening, and a list that scrolls by whole rows. The touch version has labeled buttons (Wrong left in red, Right right in green, a smaller Skip between them) and steps that expand in place when tapped. Swipe was deliberately left out to keep it minimal.

## What is real and what is invented

- **Sample data.** Ten support tickets adapted from `fixtures.json` in this repository (the BrightCart returns agent, tickets T-1041 to T-1052). The planted mistakes in those fixtures are deliberate.
- **Hand edit.** Ticket T-1046 was extended to two customer turns so the prototype has a multi-turn run.
- **Invented.** Every checker score. No model was run.
- **No connection to Kitaru.** The pages read no API and save nothing. The e-ink page has a panel showing what a real device would save.
- **Not regenerable from the repository.** The script that built the sample queue was a throwaway and is not committed. The queue is embedded in each HTML file as the `ITEMS` constant; edit it there.

## Facts about Kitaru that the idea depends on

Checked on 2026-12-27. Re-check before relying on them.

- On `develop` (tip `e4b9421`), "calibrate" appears only in docs, not in `src/`.
- The calibration work is an unmerged stack in `zenml-io/kitaru`: #1674 (evaluator result specs), then #1651 (expectations and calibration v1), then #1754 (calibration v2 backend, branch `aral/calibration-redesign`), then #1772 (a calibration workbench, branch `feat/kitaru-mcp-calibration-workbench-app`). The frontend counterpart is `zenml-io/zenml-frontend-monorepo` #1268. It targets Kitaru 0.32.0.
- In that stack, a human label is called an expectation: the expected result for one evaluator on one session, with a status (proposed or confirmed) and a source (human or agent).
- **Gap: expectations are per session, the prototypes mark one step.** A real version needs either per-step labels in the backend or a different question on screen.
- **Gap: no ordering by uncertainty.** The endpoint that lists unlabeled sessions returns newest first. "Show me what the checker is unsure about" would need new backend work.
- The existing review screen already has a keyboard flow (1/2/3 for verdicts, J/K to move, N for a note), in `shared/kitaru/src/modules/investigations/ui/ReviewKeyboardLegend.tsx` in the frontend repository.
- Kitaru already has a device sign-in flow (a short code confirmed in the dashboard), used by the CLI.

## Findings on shipping it as a web page

From reading `zenml-io/zenml-frontend-monorepo`:

- Both the open-source Kitaru UI and the ZenML Pro UI mount screens from one shared package, `shared/kitaru`. A touch calibration screen would be one new screen there.
- Shared screens cannot ask whether they are running in Pro. Each app chooses which screens to mount, so "Pro only" means mounting it in the Pro app and not the other.
- Neither app has a home-screen settings file (a web app manifest). The open-source app has only a home-screen icon image. Both would need the file added.
- Pro is the easier home: it already has a public secure address and a login. A local open-source server lives at `localhost` on a laptop, which an iPad cannot reach without exposing the laptop on the network.
- **Unverified:** whether sign-in survives being opened from the home-screen icon. iOS keeps a home-screen site's storage separate from Safari's. Expect one extra sign-in; test on a real iPad.
- **Process:** the frontend repository requires bringing in Zuri (@znegrin) before building anything users will see, and requesting his review on the pull request.

## Hardware options, if the device idea is revived

Prices are from retailer listings in December 2026 and vary.

| Device | Screen | Controls | Rough price | Verdict |
| --- | --- | --- | --- | --- |
| Seeed reTerminal E1001 | 7.5", 800×480, black and white | 3 buttons on the top edge | about $79 | Closest match: cased, battery, Wi-Fi, programmable. No knob. |
| Elecrow CrowPanel 5.79" | 272×792, long and thin | small rotary switch plus 2 buttons | about $32 | Cheapest, bare board, awkward screen shape |
| Inkplate 6 | 6", 800×600 | possibly 3 touch pads (sources conflict) | about €110 | Best screen shape, weaker buttons |
| M5PaperS3 | 4.7", touch | one side button | about $59 | Too small; listed as discontinued by several shops |
| Boox Go 7 (Android e-reader) | 7", touch | 2 page-turn buttons | about $250 to $270 | Would run the touch page in its browser with no firmware |
| Pimoroni Inky Frame 7.3" | color | 5 buttons | about £95 | Ruled out: a refresh takes 20 to 30 seconds |

Notes: color e-ink is too slow for paging through steps. The microcontroller boards do not run web pages, so the screens would have to be rewritten as device firmware. Whether the reTerminal's panel supports fast partial refresh was not checked.

Sources: [CNX Software on the reTerminal E1001](https://www.cnx-software.com/2025/09/06/reterminal-e1001-e1002-esp32-s3-monochrome-color-epaper-displays/), [Seeed wiki](https://wiki.seeedstudio.com/reterminal_e10xx_main_page/), [Elecrow wiki](https://elecrow.com/wiki/CrowPanel_ESP32_E-paper_5.79-inch_HMI_Display.html), [Soldered Inkplate 6](https://soldered.com/product/inkplate-6-6-e-paper-board/), [M5Stack PaperS3 docs](https://docs.m5stack.com/en/core/papers3), [Raspberry Pi Magazine on the Inky Frame](https://magazine.raspberrypi.com/articles/inky-frame-7-3-review), [Boox Go 7 specs](https://frontdeskreview.com/product/e-readers/boox-go-7.md).

## Background on small checker models

Read as background only; most sources were vendor pages or preprints and were not independently verified. jev is TypeSafe's "System One" model: you ask a typed question and it returns a probability. Explosion (the makers of spaCy) argue for using a large model to propose labels, a person to correct them, and a small model trained on the result. Papers on jev-style models say the probabilities need calibrating on your own data, which is what a marking device would supply.

## Decisions and preferences to respect

- The touch page is the direction. The e-ink device is kept as a showpiece idea.
- Keep the design minimal.
- Always show intermediate steps and multi-turn conversations.
- Labeled controls; avoid anything easy to press by mistake.
- Possibly Pro only. This is a product decision that has not been made.
- The owner works from an iPad, so anything to review must be viewable there.

## Not tested

- Neither prototype was tried on a physical iPad. Both were walked through in desktop Chromium at iPad and phone sizes with no errors.
- No screen reader pass.

## Possible next steps

1. Try the touch prototype on an iPad and note what feels slow or easy to mis-tap. Swipe to answer is the obvious addition if tapping is slow.
2. Decide the per-step versus per-session question, since it determines whether backend work is needed.
3. Once the calibration stack merges, sketch the screen in `shared/kitaru` against the real calibration endpoints, after talking to Zuri.
4. Test home-screen sign-in on a real iPad against a Pro workspace.
5. For marketing: a short video of the touch prototype, or one reTerminal E1001 as a physical demo.
