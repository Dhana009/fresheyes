# fresheyes

fresheyes is a Claude Code plugin that reviews any piece of work with fresh reviewers: sessions with no chat history, one perspective each.
It sets the pass bar first, finds the problems once with several reviewers, then checks only whether each fix worked and whether it broke anything.
It stops at three rounds and hands what is left to the person, and every rule it follows rests on a knowledge page shipped in `knowledge/`.

**Status:** design done, build in progress.

## Install

```
/plugin install fresheyes@<marketplace>   # placeholder: set when the first release is published
```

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
