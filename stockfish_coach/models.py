from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class MoveAnalysis:
    move_number: int
    side: str
    san_move: str
    played_move_uci: str
    fen_before: str
    evaluation_before: str
    evaluation_after: str
    eval_loss_cp: int
    best_move: str
    best_move_uci: str
    principal_variation: str
    classification: str


@dataclass
class GameAnalysis:
    headers: dict[str, str]
    moves: list[MoveAnalysis]
    critical_moves: list[MoveAnalysis]
    focus_player: str | None = None
    focus_side: str | None = None
    coach_comments: dict[tuple[int, str], str] = field(default_factory=dict)
