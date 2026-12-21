# go-game

A Go (the board game) project built around one rules engine:

- **Watch** games on a board in the browser, and replay saved SGF files
- **Train** RL agents in a Gymnasium environment
- **Play** against a bot you trained, as a human
- **Compete**: write a bot against one `Agent` interface and enter it in a tournament with other people's bots

## Status

Planning is done, implementation starts at slice V1 (the rules engine).

- [`docs/PLAN.md`](docs/PLAN.md): problem, scope, requirements, shape
- [`docs/SLICES.md`](docs/SLICES.md): eight build slices with test plans
- [`docs/adr/`](docs/adr): seven architecture decisions
- [`docs/QUESTIONS.md`](docs/QUESTIONS.md): decision register
- [`docs/plan.html`](docs/plan.html): the original decision page (superseded by the above)

## Development

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
pytest
ruff check .
```

## Layout

```
src/goarena/   package (engine, agents, env, web, tournament will live here)
tests/         tests
docs/          plan and decision register
```

## License

MIT
