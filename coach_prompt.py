from __future__ import annotations

from stockfish_coach.coaching import generate_coaching_comments as _generate_coaching_comments
from stockfish_coach.models import GameAnalysis, MoveAnalysis


def generate_coaching_comments(headers: dict, critical_moves: list[dict], model: str) -> dict[tuple[int, str], str]:
    report = GameAnalysis(
        headers=headers,
        moves=[],
        critical_moves=[MoveAnalysis(**move) for move in critical_moves],
    )
    return _generate_coaching_comments(report, model)
