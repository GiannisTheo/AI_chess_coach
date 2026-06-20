from __future__ import annotations

from dataclasses import asdict

from stockfish_coach.analysis import analyze_games
from stockfish_coach.game_sources import load_games_from_pgn_file


def analyze_game(pgn_path: str, stockfish_path: str, depth: int) -> tuple[dict, list[dict]]:
    games = load_games_from_pgn_file(pgn_path)
    report = analyze_games(games[:1], stockfish_path, depth, critical_limit=3, focus_player=None)[0]
    return report.headers, [asdict(move) for move in report.moves]


def top_critical_moves(move_rows: list[dict], limit: int = 3) -> list[dict]:
    critical_rows = [row for row in move_rows if row["classification"] != "normal"]
    rows = critical_rows or move_rows
    return sorted(rows, key=lambda row: row["eval_loss_cp"], reverse=True)[:limit]
