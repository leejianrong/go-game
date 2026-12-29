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

## Documentation

From the repository root, run `make docs` to build the site and check internal links.
Run `make docs-serve` to preview it. The docs commands use Python 3.12 and the locked
`docs` dependency group.

The `docs` workflow publishes the site to <https://leejianrong.github.io/go-game/> when docs
change on `main`. To redeploy by hand, run it from the Actions tab (anyone with write access can).

In PowerShell, you can run the same commands directly without Make:

```powershell
uv run --locked --group docs --python 3.12 zensical build --strict
uv run --locked --group docs --python 3.12 python scripts/serve_docs.py
```

If uv is available only in the project's virtual environment, replace `uv` with
`& .\.venv\Scripts\uv.exe` in those commands.

Open the address printed by the preview and press **Ctrl+C** in the terminal to stop it.
Edit [the homepage](docs/index.md) or [Getting started](docs/guides/quick-start.md)
while the preview is running to see your changes. Navigation and publishing exclusions
are set in `zensical.toml`. The generated `site/` directory is ignored by Git.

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
