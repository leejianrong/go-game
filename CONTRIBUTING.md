# Contributing

## Set up

Requires Python 3.10+ and [uv](https://docs.astral.sh/uv/).

```bash
git clone https://github.com/leejianrong/go-game && cd go-game
make install    # locked dependencies into .venv
make hooks      # pre-push gate: gitleaks and make check (once per clone)
make            # list all targets
```

Install [gitleaks](https://github.com/gitleaks/gitleaks) too, or the hook skips the secret scan.

## Before you push

```bash
make check      # ruff lint and format check, plus unit tests
```

Integration tests (`make test-integration`), browser tests (`make test-e2e`, after
`uv run playwright install chromium`) and the speed benchmark (`make bench`) run in CI.
Bypass the hook once with `git push --no-verify` for a docs-only change. CI is still the real gate.

## Workflow

1. Pick a card from the [board](https://github.com/users/leejianrong/projects/2). Work is planned
   as vertical slices in [docs/SLICES.md](docs/SLICES.md); the end-to-end lines in each slice are
   its acceptance criteria.
2. Branch from fresh `main`, one branch per slice or task. Merging a PR deletes its remote branch.
3. Open a PR. `main` only accepts PRs, and only once every CI job passes.
4. Update the README and `CONTRIBUTING.md` in the same PR if you change a command or the public interface.

## Tests

- `tests/unit`: no files, processes or network. This is the fast layer.
- `tests/integration`: subprocesses, files, long loops. Mark with `@pytest.mark.integration`.
- `tests/e2e`: a real browser against a running server. Mark with `@pytest.mark.e2e`.
- Every bug fix starts with a failing test. Seed every random generator, and never depend on timing.

## Decisions

Architecture decisions are recorded in [docs/adr/](docs/adr/). To change one, add a new ADR that
supersedes it instead of editing an accepted one.

## Dependencies

Add them with `uv add` (runtime) or `uv add --optional dev <package>` (dev) and commit `uv.lock`. Never commit
`.env` files, model checkpoints or `runs/`.

## License

By contributing you agree that your work is licensed under the [Apache License 2.0](LICENSE).
