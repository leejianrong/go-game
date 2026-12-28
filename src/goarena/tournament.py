"""Round robin over a folder of bot files (ADR-0006)."""

import csv
import json
import random
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from itertools import permutations
from pathlib import Path

from goarena.agents import Agent, BotLoadError
from goarena.match import BotFailure, Result, play_match
from goarena.ratings import fit
from goarena.remote import STARTUP_LIMIT, RemoteAgent, write_log

SCHEMA_VERSION = 1


@dataclass(frozen=True)
class Game:
    number: int
    black: str
    white: str
    seed: int

    @property
    def file(self) -> str:
        return f"{self.number:04d}-{self.black}-vs-{self.white}.sgf"


def schedule(bots: list[str], games: int, seed: int) -> list[Game]:
    """Every ordered pair, so each bot takes black against each other bot `games` times."""
    pairs = [pair for pair in permutations(sorted(bots), 2) for _ in range(games)]
    return [
        Game(number, black, white, random.Random(f"{seed}:{number}").getrandbits(48))
        for number, (black, white) in enumerate(pairs, start=1)
    ]


class _Broken(Agent):
    """Stands in for a bot that would not start, so it forfeits instead of stopping the run."""

    def __init__(self, error: str):
        self._error = error

    def reset(self, board_size: int, color: int, komi: float) -> None:
        raise BotFailure("load_failed", self._error)

    def close(self) -> str:
        return ""


def _play(
    game: Game, bots: dict[str, Path], out: Path, startup_limit: float, **rules: float
) -> Result:
    agents = []
    for name in (game.black, game.white):
        try:
            agent = RemoteAgent(bots[name], startup_limit)
        except BotLoadError as error:
            agent = _Broken(str(error))
        # The file name identifies a bot; two bots may give themselves the same name.
        agent.name = name
        agents.append(agent)
    try:
        result = play_match(*agents, seed=game.seed, **rules)
    finally:
        black, white = (agent.close() for agent in agents)
    path = out / game.file
    path.write_text(result.sgf(), encoding="utf-8")
    write_log(path, black=black, white=white)
    return result


def standings(bots: list[str], games: list[dict]) -> list[dict]:
    pairs = [
        (g["winner_bot"], g["white"] if g["winner_bot"] == g["black"] else g["black"])
        for g in games
    ]
    ratings = fit(bots, pairs)
    table = [
        {
            "bot": bot,
            "rating": round(ratings[bot], 1),
            "games": sum(bot in pair for pair in pairs),
            "wins": sum(winner == bot for winner, _ in pairs),
            "losses": sum(loser == bot for _, loser in pairs),
        }
        for bot in bots
    ]
    table.sort(key=lambda row: (-row["rating"], row["bot"]))
    return [{"rank": rank} | row for rank, row in enumerate(table, start=1)]


def bot_files(folder: Path) -> dict[str, Path]:
    return {p.stem: p for p in sorted(folder.glob("*.py")) if not p.name.startswith("_")}


def run_tournament(
    folder: Path,
    out: Path,
    *,
    games: int = 2,
    seed: int = 0,
    size: int = 9,
    komi: float = 7.5,
    time_limit: float = 5.0,
    jobs: int = 1,
    startup_limit: float = STARTUP_LIMIT,
    on_game=None,
) -> dict:
    """Play every game and write results.json, standings.csv and the SGFs into out."""
    bots = bot_files(folder)
    if len(bots) < 2:
        raise ValueError(f"{folder} needs at least two bot files, found {len(bots)}")
    out.mkdir(parents=True, exist_ok=True)

    def play(game: Game) -> dict:
        result = _play(game, bots, out, startup_limit, size=size, komi=komi, time_limit=time_limit)
        record = result.as_dict()
        # No timings or process details here: the same seed must give the same bytes.
        entry = {
            "file": game.file,
            "black": game.black,
            "white": game.white,
            "winner": result.winner,
            "winner_bot": game.black if result.winner == "black" else game.white,
            "reason": result.reason,
            "score": record["score"],
            "moves": record["moves"],
        }
        if on_game:
            on_game(entry)
        return entry

    with ThreadPoolExecutor(max_workers=jobs) as pool:
        try:
            played = list(pool.map(play, schedule(list(bots), games, seed)))
        except KeyboardInterrupt:
            pool.shutdown(cancel_futures=True)  # finish the games in progress, start no more
            raise

    table = standings(list(bots), played)
    report = {
        "schema_version": SCHEMA_VERSION,
        "rules": {
            "size": size,
            "komi": komi,
            "scoring": "chinese area",
            "superko": "positional",
            "suicide": "illegal",
            "move_limit": 4 * size * size,
            "time_limit": time_limit,
        },
        "seed": seed,
        "games_per_colour": games,
        "standings": table,
        "wins": {
            a: {
                b: sum(g["winner_bot"] == a and b in (g["black"], g["white"]) for g in played)
                for b in bots
                if b != a
            }
            for a in bots
        },
        "games": played,
    }
    (out / "results.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    with (out / "standings.csv").open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=list(table[0]))
        writer.writeheader()
        writer.writerows(table)
    return report
