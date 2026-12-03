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
