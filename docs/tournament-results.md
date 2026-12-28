# Tournament output

`goarena tournament <folder>` writes `runs/tournament-<n>/`:

- `results.json`, described below
- `standings.csv`: `rank,bot,rating,games,wins,losses`
- one SGF per game, with the reason it ended in the root comment
- a `.log` beside a game if a bot printed anything or crashed

## results.json, schema_version 1

| Key | Value |
|-----|-------|
| `schema_version` | `1` |
| `rules` | `size`, `komi`, `scoring`, `superko`, `suicide`, `move_limit`, `time_limit` |
| `seed`, `games_per_colour` | the settings of the run |
| `standings` | best first: `rank`, `bot`, `rating`, `games`, `wins`, `losses` |
| `wins` | `wins[a][b]` is how many games `a` won against `b` |
| `games` | `file`, `black`, `white`, `winner` (colour), `winner_bot`, `reason`, `score`, `moves` |

A bot is identified by its file name without `.py`. `reason` is `score`, `move_limit`, `resign`,
`illegal_move`, `timeout`, `crash`, `bad_output` or `load_failed`. `score` is `null` when the game
did not end on the board.

The file holds no timestamps or timings: the same seed and deterministic bots give the same bytes.
Ratings are a Bradley-Terry fit with half a virtual win each way between bots that met, so an
unbeaten bot still gets a finite number.
