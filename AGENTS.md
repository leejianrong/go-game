# go-game

Go (the board game) arena: one rules engine behind a browser board, a Gymnasium env, a bot interface and a tournament runner, so people can pit their own bots against each other. Python 3.10+, package `goarena` in `src/goarena/`.

Trust the code over the docs where they disagree, and fix the docs in the same PR.

## Rules that matter most

- Never push to `main`; it only accepts PRs (ruleset `protect-main`). The ruleset requires every CI job to pass; if you rename or add a job in `ci.yml`, update its required checks too.
- One branch per slice or task, off fresh `main`. Run `make check` before pushing; the pre-push hook runs it (`make hooks` installs the hook once per clone).
- Only `GameState.play` advances a game. Never add a second write path (match runner, env and web UI all go through it). `engine.playout` only estimates positions for MCTS: it skips ko, so never use it for a real game.
- Tests are deterministic: seed every RNG, no wall-clock dependence. A bug fix starts with a failing test.
- A new decision, or a change to one in `docs/adr/`, needs a new ADR that supersedes the old one. Rules (scoring, komi, superko) are ADR-0007.

## Commands

Use `uv`, not `pip`. `make` with no target lists everything.

```
make install    # uv sync --frozen --extra dev
make check      # ruff lint+format check, then tests/unit. The pre-push gate
make serve      # web board (8000, or a free port)
make test-integration, make test-e2e, make bench   # CI runs these; not part of make check
```

Add dependencies with `uv add` and commit `uv.lock`. CI installs with `--frozen`. `make test-e2e` needs `uv run playwright install chromium` once.

## Gotchas

- A move is an int `row*N+col`; pass is `N*N`. In SGF the column letter comes first (`dc` is column d, row c).
- Mark tests that spawn processes, read files or run long loops with `@pytest.mark.integration` and keep them under `tests/integration/`; `tests/unit` must need nothing external.
- Changing move generation or how bots are seeded changes seeded games: re-run the README's `--seed 1` example and update its output.
- Changing the keys in `results.json` means bumping `SCHEMA_VERSION` and updating `docs/tournament-results.md`.
- The web server loads only bot files listed in its bots folder and checks Host and Origin; loading a bot runs its code, so keep both checks.
- Never commit `.env`, model checkpoints (`*.pt`, `*.ckpt`) or `runs/`. `gitleaks` runs in the hook and in CI.

## Where things are

- Plan, scope and requirements: `docs/PLAN.md`. Slices with acceptance tests: `docs/SLICES.md`. Decisions: `docs/adr/`. Open questions: `docs/QUESTIONS.md`.
- Work tracking: GitHub project 2 (`gh project item-list 2 --owner leejianrong`), one issue per slice or task. Statuses: Backlog, Ready, In Progress, In Review, Done. Move your card when you start and when you open the PR; a PR that says `Closes #N` closes the issue on merge.
- If you change a command or public interface, update `README.md` and `CONTRIBUTING.md` in the same PR.
