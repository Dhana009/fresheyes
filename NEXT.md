# Next version

Asks held for a later version, with where each came from and why it waits.

| Ask | From | Why later |
|---|---|---|

* **Group findings on one line** ("flag the class"): the live test had 4 findings on one line from different checklist items.
* **From the v0.2 code review (late finds):**
  * the notice grace sends a notice again when a second session starts within 60 s;
  * add a test of the break checker's repeat check on an image;
  * check all four bad `--work` paths through the CLI;
  * test lowering `default_level` from the plugin layer.
* **v0.2 code review Nits:**
  * `seconds` includes the waits for the person;
  * `fixed` counts Nits;
  * "reviews started" leaves out open cycles;
  * `check` accepts any request perspective for any kind, and ignores the `own` run;
  * `--name notes` and the target `notes` share a folder;
  * the cause finder's goal names the id;
  * `hub.test.tsx` runs only under `claude plugin test`.
* **From live check 5b (hub tab):**
  * plugboard's MOD_CONTRACT.md section 7 and ARCHITECTURE.md section 7 show the tab hook's matcher without `plugin`,
    which hears nothing under the real hub on claude 2.1.335; that is plugboard's to fix;
  * plugboard's scripts/check-render.mjs flags the tab's render for reading the log with `$.fs` while drawing
    (slow-await); it drew in 69 ms live, but the rule asks to draw from state.

## Found at the v0.4.0 release (2026-12-03)

* The live test LiveAskTest fails on v0.3.0 and v0.4.0 alike, but the ask itself works in a real install (checked
  2026-12-03 on Claude Code 2.1.334: PreToolUse:Agent returned "fresheyes asks…" and the agent ran fresheyes). The
  test's setup (temporary HOME, `--setting-sources local`, `--plugin-dir`) is what fails: find why its hook does not
  run there, and fix the test.
* A ruling typed in a session whose project is not the reviewed project is refused ("has no cycle"): the
  UserPromptSubmit hook looks only in the session's own project (docs/design/v0.4/plan.md, "Found while reviewing").

## From the v0.4.1 code review (2026-12-03, Nits, noted)

* `add-kind` with no `--level` writes `medium` into the kind, so the `default_level` setting never reaches it.
* `add-kind`: if writing the checklist file fails after the kind file was written, the kind file stays.
* A bad `--effort` pair is answered with the example `reviewers=opus`, a model.
* `hook_review`: an error loading settings or the queue exits 0, though its docstring says an error wakes the writer.
* The quick Stop hook now does three jobs (learn reminder, ask first, background line); consider splitting.
* `userconfig.bin_command` builds the front-door path, which is not the hub's job.
