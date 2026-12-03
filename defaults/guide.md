# fresheyes: the review system here

fresheyes reviews work with fresh reviewers that never saw how it was made. It sets the pass bar first, finds problems
once, has a fresh fixer make the fixes, then asks only "is it fixed?" and "did the fix break anything?", and hands
what is left to the person after a few rounds.

**Use it for every review.** When the person asks you to review, check, assess or find problems in something, or
you are about to check work yourself (yours or another agent's) or start a subagent to do so, that is a review: run
fresheyes and answer from its findings. Even for one short file or a screenshot, use `--level light` rather than
your own read. You read the work through the request and your own context, and that is exactly what a fresh reviewer
does not do. Any work counts: code, a script, a test plan, a doc, a screenshot. Save anything that is not a file in the
project (test output, a page) into the project first.

    {bin} review --work path/one --work path/two --ask "what was asked" --level medium --why "who relies on it"

fresheyes reads what the person asked from their own messages in this chat; `--ask` is your one-line summary, shown in
the report, never judged against. Add `--check "a question"` (up to 10) for checks of your own; `--model reviewers=<model>` or `--effort <role>=<effort>`
if the work needs it, within the person's limits. Run `{bin} review <id>` again for each next step.

**Pick the level by risk, not size:**
* light: a mistake stays local, the work is short-lived, nobody else relies on it.
* medium: the usual; other work builds on it.
* strong: a mistake spreads (shared code, auth, data, money, deletes), the work lives long, or people rely on it.
* Unsure means one level up. Say why in `--why`. The settings may raise the level; the output says so. Why: the
  plugin's `knowledge/reviewing-work/review-depth-follows-risk.md`.

**During a review:**
* Mark each finding: `{bin} decide <id> <finding> fix`, or `contest --evidence "..."` when it is wrong.
* With the fresh fixer (the default), do not edit the work yourself while a cycle is open: the fixer makes the fixes.
* When it waits for the person, tell them in one line. Only the person rules, by typing `fresheyes rule ...`.
* `{bin} status <id>` shows where a review stands; the report path is in every output.
* A new kind of review: ask the person which files, what to check and how strict, then `{bin} add-kind ...` (see `/fresheyes`).

**After a review, fix the source too.** When the work was made by following a skill, a plugin, a character or a rule
file, each finding fixed in the work is that file's mistake as well, and it comes back unless that file changes. If the
finding is something every future piece of work of this kind should get right, the file is missing it: add it. Treat a
check the person gave as such a rule unless they said it was a one-off. When the review ends, ask the person, and only
after their yes fix that file and add the case to its tests as `evals/<case>/prompt.md` with `graders/criteria.md` (the
form `claude plugin eval` runs), then record it: `{bin} learned <id> --source <file> --test <case folder>`. When
nothing made it, record `{bin} learned <id> --none --why "..."`.
