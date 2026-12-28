"""JSON lines exchanged between the match runner and a bot worker process."""

import json
import random

import numpy as np


def encode(message: dict) -> str:
    return json.dumps(message, separators=(",", ":")) + "\n"


def decode(line: str) -> dict:
    """Raises ValueError unless the line is one JSON object."""
    message = json.loads(line)
    if not isinstance(message, dict):
        raise ValueError("expected a JSON object")  # noqa: TRY004 - one error type for junk
    return message


def seed_bot(seed: int) -> None:
    """Seed the generators a bot may draw from, the same way in either kind of process."""
    random.seed(seed)
    np.random.seed(seed % 2**32)
