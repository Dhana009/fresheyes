# fresheyes

fresheyes is a Claude Code plugin that reviews work with fresh reviewers: sessions with no chat history, one perspective each.
It sets the pass bar first, finds the problems once with several reviewers, then checks only whether each fix worked and whether it broke anything.
It stops at three rounds and hands what is left to the person, and every rule it follows rests on a knowledge page shipped in `knowledge/`.

**Status:** v0.1.0. 115 tests (114 run by default, 1 live test with the real `claude`, run before release); tested live
end to end: review on request, the automatic review at turn end, and plugboard's hub.

**What it reviews in v0.1:** requirements lists only, files matching `**/requirements*.md` (so `requirements-signup.md`
is reviewed and `signup-requirements.md` is not). To widen the names, set `kinds.requirements.paths` in your
settings. Any other file is refused with "unknown kind". Designs, decision records, characters and code need their
own review types, planned for a later version (`NEXT.md`).

## How it works

1. **The pass bar first.** Blocker and Major block, Nits never do; the bar is fixed for the cycle.
2. **Find once, widely.** Fresh `claude -p` processes, one perspective each, sized to the work, read only a copy of the
   file; code checks each finding's evidence and merges them into one list.
3. **A fresh fixer fixes.** You mark each finding `fix` or `contest`; a fresh session makes the fixes, within a size
   budget. Contests go to you, never back to a reviewer.
4. **Only two questions after that.** "Is it fixed?" per finding, and "did the fix break anything?" on the changed lines.
   Anything else found late is one line in the report and never blocks.
5. **A fix that fails twice goes to a fresh cause finder**, whose answer goes to the next fixer and to you.
6. **Three rounds, then you decide.** Two cycles in a row without a pass also come to you.

## Install

```
/plugin marketplace add Dhana009/fresheyes
/plugin install fresheyes@fresheyes
```

Then `/reload-plugins`. Needs Claude Code 2.1.332 or later and `python3`. Review a file with `/fresheyes review <file>`;
with automatic review on (the default), a changed requirements file is reviewed when the turn ends.

**Settings:** with [plugboard](https://github.com/Dhana009/plugboard) installed, every simple setting (model and effort
per step, never above `high`; fresh or author fixer; round cap; automatic review on or off) is a switch on `/hub`,
and a review that waits for you sends a notice. Without it, use `/config`.

## What is here

* `docs/design/`: the design, the spec, the build plan, and the owner's asks and decisions (`decisions.md`).
* `docs/design/review/`: the records of the design's own review (cycle 1, rounds 1 to 4, and the causes).
* `knowledge/reviewing-work/`: the knowledge pages each rule of the loop rests on (`index.md` is the map).
* `knowledge/references/`: the excerpts and study notes those pages cite; `LICENSES.md` says which are copied and which are stubs.
* `knowledge/research/`: the research behind the pages: what goes wrong when agents review, and why review rounds never end.
* `NEXT.md`: asks held for the next version.

## Credits

* Built on the [Elephant-Goldfish Model](https://github.com/google/elephant-goldfish-model) by Google (Apache-2.0).
* Plugs into plugboard, built on [claude-mods](https://github.com/Plagemes/claude-mods) by Plagemes (MIT).

See `NOTICE`. Licensed under the MIT licence (`LICENSE`).
