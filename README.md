# go-game

A Go (the board game) project built around one rules engine:

- **Watch** games on a board in the browser, and replay saved SGF files
- **Train** RL agents in a Gymnasium environment
- **Play** against a bot you trained, as a human
- **Compete**: write a bot against one `Agent` interface and enter it in a tournament with other people's bots

## Status

Planning is done, implementation has not started. The plan, with six open decisions, is in
[`docs/plan.html`](docs/plan.html) and the decision register in [`docs/QUESTIONS.md`](docs/QUESTIONS.md).
The scaffold assumes the recommended choices (Python core), which may change.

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
