# go-game: Slices

Vertical increments. Each ends in something you can demonstrate. V1 confronts the riskiest unknown: correct rules and engine speed in Python.

## V1: Rules engine and a random game in the terminal

**Delivers:** R1, R7 (SGF out)

**Build plan**
1. `GameState` with numpy board, group/liberty detection, capture, suicide rejection, positional superko (Zobrist), pass handling, game end
2. Area scoring with komi 7.5, move cap 4*N*N
3. SGF writer and reader; ASCII renderer
4. `RandomAgent` that never fills its own eye; plain loop driving two random agents
5. `goarena show` and a throwaway `python -m goarena.demo`
6. Benchmark script for random moves/s on 9x9

**Demo:** run the demo; two random bots play a full 9x9 game, the board prints at the end with the score, and a `.sgf` file opens in any SGF viewer.

**Rests on assumptions:** A1/ADR-0007 (rules), A8 (speed floor). If speed is far below 2,000 moves/s, we reconsider ADR-0001 before building further.

### Test plan

#### End-to-end
- 1000 seeded random 9x9 games all terminate, none raises, all produce a winner
- A written SGF reloads to an identical final board
- Benchmark prints at least 2,000 random moves/s on 9x9 on the dev machine

#### Integration
- Known positions in ASCII: single capture, multi-stone capture, capture on edge and corner, snapback
- Ko: immediate recapture is illegal; superko cycle of length > 2 is illegal
- Suicide illegal unless it captures
- Scoring: known final positions give the expected area counts and winner, including seki-free simple cases

#### Unit
- Zobrist hash is identical for the same position reached by different move orders
- Point/pass indexing round-trips to SGF coordinates for sizes 5, 9, 19
- Illegal move on an occupied point raises `IllegalMove`

## V2: Agent interface and match runner

**Delivers:** R2, R7, R8 (partial)

**Build plan**
1. `Agent` protocol, `API_VERSION`, loader from a file path (`make_agent`)
2. `Match` with legality check, per-move time accounting (in-process), `Result`
3. `goarena play a.py b.py --json`, exit codes (0 finished, 2 bad bot file)
4. Write SGF per game into `runs/`

**Demo:** `goarena play bots/random.py bots/random.py --json` prints a JSON result and writes an SGF.

### Test plan

#### End-to-end
- CLI run of two random bots exits 0, prints valid JSON with `winner`, `score`, `reason`, and an SGF exists
- A bot file with a wrong `API_VERSION` exits non-zero with a clear message

#### Integration
- Scripted bots produce an expected move sequence and result
- A bot that returns an illegal move loses with reason `illegal_move`

#### Unit
- Loader rejects a file with no `make_agent`
- `Result` serialises to the documented JSON shape

## V3: Web board, watch and replay

**Delivers:** R4

**Build plan**
1. FastAPI app on 127.0.0.1, static front end (SVG board, no build step)
2. `/replay`: load an SGF, slider and play/pause
3. `/watch`: start a bot-vs-bot match, stream moves over WebSocket
4. `goarena serve`

**Demo:** open the browser, pick two bots, watch the game live, then scrub the saved game in replay.

### Test plan

#### End-to-end
- Browser test (Playwright): start a random-vs-random game, the board shows stones appearing and a final score
- Replay of a known SGF shows the final board equal to the engine's

#### Integration
- WebSocket stream emits one message per move in order, then a result message
- Replay endpoint rejects malformed SGF with a 400 and message

#### Unit
- SGF to move-list JSON conversion for the replay endpoint

## V4: Human vs bot

**Delivers:** R5 (browser part)

**Build plan**
1. `HumanAgent` that awaits a move from the web layer
2. Click-to-play, pass, resign, illegal-move feedback, captures and score display
3. Bot picker from a folder of agent files

**Demo:** play a full 9x9 game against the random bot in the browser and see the final score.

### Test plan

#### End-to-end
- Playwright: click a point, the stone appears and the bot replies; clicking an occupied point shows an error and does not change the board
- Resign ends the game with the bot as winner

#### Integration
- Two clients cannot both control the human side (second is rejected)
- Human move goes through `GameState.play` (a superko-illegal click is refused)

#### Unit
- `HumanAgent` returns the submitted move and times out per configured limit

## V5: Gymnasium environment

**Delivers:** R6

**Build plan**
1. `GoEnv` per ADR-0003: obs planes, action mask, reward, `agent_color`, `illegal` option
2. Register `goarena/Go-v0`
3. Example script: random policy with masking against the random opponent
4. Run `gymnasium.utils.env_checker.check_env`

**Demo:** run the example script; it plays 100 episodes and prints win rate and steps/s.

**Rests on assumptions:** ADR-0003 observation layout. If an RL library needs a different layout, change in one place.

### Test plan

#### End-to-end
- 100 episodes with masked-random policy all terminate with reward +1 or -1
- `check_env` passes

#### Integration
- With `agent_color="white"` the opponent moves first in `reset` and the obs reflects it
- Selecting a masked action raises `ValueError`; with `illegal="loss"` the episode ends with reward -1

#### Unit
- `action_mask` marks pass always legal and occupied points illegal
- Observation planes flip own/opponent correctly when the agent is white

## V6: Subprocess isolation and timeouts

**Delivers:** R3

**Build plan**
1. `Worker` entry point and JSON-lines protocol; `RemoteAgent`
2. Per-move timeout kill, crash detection, malformed-output handling
3. Capture stderr into the game log
4. `goarena play --isolate`

**Demo:** play a normal bot against bots that hang, crash and print junk; each loses with the correct reason and the CLI exits 0.

### Test plan

#### End-to-end
- Hanging bot loses with `timeout` within limit + 1s and no process is left running
- Crashing bot loses with `crash`; junk output loses with `bad_output`

#### Integration
- Same two bots give the same moves in-process and isolated
- A bot's stdout prints cannot corrupt the protocol (redirected to stderr in the worker)

#### Unit
- JSON line encode/decode round-trips a `GameState` summary

## V7: Tournament runner and ratings

**Delivers:** R0, R7

**Build plan**
1. Scheduler: ordered pairs x N games, seeded, optional parallel workers
2. Collect results; Bradley-Terry fit, Elo scaling, win matrix
3. Write `results.json`, `standings.csv`, SGF per game
4. `goarena tournament <dir>`; tournament page in the UI with click-through to replay
5. Fix and document the rule set used in the output header

**Demo:** run a tournament over a folder of 4 bots (random, a deliberately weak bot, the MCTS stub, one hanging bot); see ranking and win matrix; open any game.

**Rests on assumptions:** ADR-0006 format; ADR-0007 rules.

### Test plan

#### End-to-end
- Tournament over 3 fake bots with strict dominance ranks them in the expected order
- Same seed twice gives byte-identical `results.json` (deterministic bots)
- Hanging bot appears last with its losses attributed to `timeout`; tournament still finishes

#### Integration
- Every ordered pair plays both colours the configured number of times
- Output files validate against the documented schema; `schema_version` present

#### Unit
- Bradley-Terry fit recovers known ratings from synthetic results
- Scheduler produces no duplicate or missing pairings

## V8: Baseline bots and checkpoint template

**Delivers:** R5 (trained-bot part), R0

**Build plan**
1. MCTS baseline (UCT, random rollouts, time-limited)
2. Minimax with alpha-beta, depth-limited, simple area evaluation, intended for small boards
3. `templates/checkpoint_agent.py`: loads a file, runs a policy with the action mask, framework-agnostic
4. Docs: "write your first bot" and "train and play your bot"

**Demo:** MCTS beats random in a 20-game match; the template loaded with a dummy policy plays a human in the browser.

**Rests on assumptions:** A8 speed. If rollouts are too slow in Python, MCTS strength is limited and a faster engine is the next step.

### Test plan

#### End-to-end
- MCTS beats random in at least 18 of 20 games on 9x9 with 2s per move
- Template agent with a dummy policy plays a full game vs a human via the web UI harness

#### Integration
- Both baselines respect `time_limit` (return within limit + 10%) and never return illegal moves over 100 positions
- Minimax on 5x5 finds a forced capture in a constructed position

#### Unit
- Template masks illegal actions before argmax
