# Questions

Statuses: `DECIDED` (user answered) · `ASSUMED` (default taken, correct it if wrong) · `FORK` (waiting on the user) · `DEFERRED` (not needed this milestone).

## Open forks

None. Round 1 closed: the owner accepted every recommendation.

## Register

| ID | Question | Status | Answer or default | Landed |
|----|----------|--------|-------------------|--------|
| F1 | Implementation language | DECIDED | Python core | ADR-0001 |
| F2 | How bots plug in and are isolated | DECIDED | Python Agent, subprocess in tournaments, GTP later | ADR-0002 |
| F3 | RL env shape | DECIDED | Gymnasium, opponent injected | ADR-0003 |
| F4 | Visualization and human play | DECIDED | Local web UI | ADR-0004 |
| F5 | Ship a trained RL agent? | DECIDED | No; env, baselines, template | ADR-0005 |
| F6 | Tournament format and rating | DECIDED | Round robin, both colours, Bradley-Terry/Elo, 5s per move | ADR-0006 |
| A1 | Rules | ASSUMED | Chinese area, positional superko, komi 7.5, suicide illegal, move cap | ADR-0007 |
| A2 | Board size | ASSUMED | 9x9 default, 5..19 | PLAN §Scope |
| A3 | Identity | ASSUMED | Move = int row*N+col, PASS = N*N; SGF games; bot name+version | PLAN §Implementation |
| A4 | Storage | ASSUMED | SGF + JSON/CSV in `runs/` | PLAN §Affordances |
| A5 | Concurrency/conflict | ASSUMED | Single write path via `GameState.play`; illegal = loss (env: raise) | PLAN §Implementation |
| A6 | Interfaces | ASSUMED | CLI `--json` and exit codes; one write path | SLICES V2 |
| A7 | Dependencies | ASSUMED | numpy, gymnasium, FastAPI, uvicorn; MIT/BSD, offline | PLAN §Assumed |
| A8 | Success numbers | ASSUMED | 1000 random games clean; >=2000 moves/s; seeded tournament reproducible | SLICES V1, V7 |
| A9 | Runtime | ASSUMED | Local machine, Python 3.10+ | PLAN §Assumed |
| A10 | Security | ASSUMED | Bots trusted; localhost only; nothing sensitive stored | PLAN §Implementation |
| A11 | Versioning | ASSUMED | `API_VERSION`, `schema_version` | PLAN §Implementation |
| D1 | Online bot submission | DEFERRED | After local tournament works | n/a |
| D2 | Non-Python bots (GTP) | DEFERRED | Interface leaves room | n/a |
| D3 | 19x19 performance / native engine | DEFERRED | Revisit after V1 benchmark and V8 | n/a |
| D4 | PettingZoo wrapper | DEFERRED | Engine is gym-free | n/a |

## Coverage

| Category | Covered by |
|----------|-----------|
| Primary user and actors | PLAN §Users |
| Scope boundary | PLAN §Scope |
| Data model and identity | A3 |
| State and storage | A4 |
| Concurrency and conflict | A5 |
| Interfaces and contracts | F2, F3, F4, A6 |
| Failure behaviour | A5, ADR-0002 |
| External dependencies | A7, F5 |
| Runtime and deployment | A9 |
| Measurable success | A8 |
| Security and secrets | A10 |
| Versioning and migration | A11 |
