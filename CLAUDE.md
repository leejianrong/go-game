# go-game

Go (the board game): rules engine, Gymnasium env, web board, bot tournament runner. Python 3.10+, package `goarena` in `src/goarena/`.

## Build status

Trust the code over these docs where they disagree, and fix the docs in the same PR.

| Slice | State |
|---|---|
| V1 rules engine | in progress (issue #1), with the random-agent demo and benchmark pending |
| V2-V8 | not started (issues #2-#8) |

Plan: `docs/PLAN.md`. Slices and acceptance tests: `docs/SLICES.md`. Decisions: `docs/adr/`. Board: https://github.com/users/leejianrong/projects/2

## Commands

```
make            # list targets
make install    # uv sync --frozen --extra dev
make check      # lint + unit tests; what the pre-push hook runs
make test       # tests/unit only
make hooks      # install the pre-push hook (once per clone)
```

## Conventions

- One branch per slice off fresh `main` (`feat/v1-rules-engine`); land by PR only, CI green first. Never push to `main`.
- Run `make check` before proposing a push. Integration and e2e tests run in CI only.
- Tests: `tests/unit` needs no files, processes or network. Mark slower ones `integration` or `e2e` and keep them in their folders.
- Every bug fix starts with a failing test. Assert behaviour, not internals.
- Tests are deterministic: seed every RNG, never depend on wall-clock timing.
- Only `GameState.play` mutates a game (ADR-0001, PLAN §Implementation). Do not add a second write path.
- Dependencies change through `uv add`/`uv lock`; commit `uv.lock`. Never commit `.env`, checkpoints or `runs/`.
- A change to a decision needs a new ADR, not an edit to an accepted one.
