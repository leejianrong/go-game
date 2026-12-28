"""Bradley-Terry ratings on an Elo scale."""

from collections import Counter
from collections.abc import Iterable
from math import log10

# A virtual half win each way between players who met, so an unbeaten bot has a finite rating.
PRIOR = 0.5


def fit(players: Iterable[str], results: Iterable[tuple[str, str]]) -> dict[str, float]:
    """Ratings from (winner, loser) pairs, averaging 1500 across players."""
    players = list(players)
    wins = Counter(results)
    met = {frozenset(pair) for pair in wins}
    games = Counter()
    for winner, loser in wins:
        games[frozenset((winner, loser))] += wins[winner, loser]
    score = {
        a: sum(wins[a, b] + (PRIOR if frozenset((a, b)) in met else 0) for b in players if b != a)
        for a in players
    }
    strength = dict.fromkeys(players, 1.0)
    for _ in range(10_000):
        updated = {}
        for a in players:
            weight = sum(
                (games[frozenset((a, b))] + 2 * PRIOR) / (strength[a] + strength[b])
                for b in players
                if frozenset((a, b)) in met
            )
            updated[a] = score[a] / weight if weight else strength[a]
        # Fix the scale: the geometric mean strength stays 1.
        mean = 10 ** (sum(log10(value) for value in updated.values()) / len(updated))
        updated = {player: value / mean for player, value in updated.items()}
        change = max(abs(log10(updated[p] / strength[p])) for p in players)
        strength = updated
        if change < 1e-9:
            break
    return {player: 1500 + 400 * log10(strength[player]) for player in players}
