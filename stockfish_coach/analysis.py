from __future__ import annotations

import os
from pathlib import Path

import chess
import chess.engine
import chess.pgn

from stockfish_coach.models import GameAnalysis, MoveAnalysis


def _score_to_cp(score: chess.engine.PovScore, color: chess.Color) -> int:
    return score.pov(color).score(mate_score=100000)


def _format_score(score: chess.engine.PovScore, color: chess.Color) -> str:
    pov_score = score.pov(color)
    if pov_score.is_mate():
        mate = pov_score.mate()
        return f"M{mate}" if mate and mate > 0 else f"-M{abs(mate)}"
    value = pov_score.score()
    return f"{value} cp" if value is not None else "unknown"


def _classify_loss(loss: int) -> str:
    if loss < 30:
        return "normal"
    if loss < 80:
        return "inaccuracy"
    if loss < 180:
        return "mistake"
    return "blunder"


def _pv_to_san(board: chess.Board, pv: list[chess.Move]) -> str:
    preview_board = board.copy()
    san_moves = []
    for move in pv:
        san_moves.append(preview_board.san(move))
        preview_board.push(move)
    return " ".join(san_moves)


def verify_stockfish_path(stockfish_path: str) -> Path:
    engine_file = Path(stockfish_path)
    if not engine_file.exists():
        raise FileNotFoundError(
            f"Stockfish binary not found: {engine_file}\n"
            "Pass a valid local executable with --stockfish-path."
        )
    if not engine_file.is_file():
        raise FileNotFoundError(f"Stockfish path is not a file: {engine_file}")
    if not os.access(engine_file, os.X_OK):
        raise FileNotFoundError(
            f"Stockfish is not executable: {engine_file}\n"
            "Make the binary executable or pass the correct file."
        )
    return engine_file


def _resolve_focus_side(headers: dict[str, str], focus_player: str | None) -> str | None:
    if not focus_player:
        return None
    white = headers.get("White", "").strip().lower()
    black = headers.get("Black", "").strip().lower()
    player = focus_player.strip().lower()
    if player == white:
        return "White"
    if player == black:
        return "Black"
    return None


def top_critical_moves(
    moves: list[MoveAnalysis],
    limit: int = 3,
    focus_side: str | None = None,
) -> list[MoveAnalysis]:
    candidate_moves = [move for move in moves if move.side == focus_side] if focus_side else moves
    critical_rows = [move for move in candidate_moves if move.classification != "normal"]
    rows = critical_rows or candidate_moves or moves
    return sorted(rows, key=lambda move: move.eval_loss_cp, reverse=True)[:limit]


def _analyze_single_game(
    game: chess.pgn.Game,
    engine: chess.engine.SimpleEngine,
    depth: int,
    critical_limit: int,
    focus_player: str | None,
) -> GameAnalysis:
    headers = dict(game.headers)
    focus_side = _resolve_focus_side(headers, focus_player)
    if focus_player and focus_side is None:
        raise ValueError(
            f"Could not match player '{focus_player}' to White or Black in game headers: "
            f"{headers.get('White', 'Unknown')} vs {headers.get('Black', 'Unknown')}"
        )
    board = game.board()
    moves: list[MoveAnalysis] = []

    for move in game.mainline_moves():
        move_number = board.fullmove_number
        side_to_move = board.turn
        side = "White" if side_to_move == chess.WHITE else "Black"
        san_move = board.san(move)
        fen_before = board.fen()

        before_info = engine.analyse(board, chess.engine.Limit(depth=depth))
        before_cp = _score_to_cp(before_info["score"], side_to_move)
        before_text = _format_score(before_info["score"], side_to_move)
        pv = before_info.get("pv", [])
        best_move = board.san(pv[0]) if pv else "N/A"
        principal_variation = _pv_to_san(board, pv[:8]) if pv else "N/A"

        board.push(move)

        after_info = engine.analyse(board, chess.engine.Limit(depth=depth))
        after_cp = _score_to_cp(after_info["score"], side_to_move)
        after_text = _format_score(after_info["score"], side_to_move)

        loss = max(0, before_cp - after_cp)
        moves.append(
            MoveAnalysis(
                move_number=move_number,
                side=side,
                san_move=san_move,
                played_move_uci=move.uci(),
                fen_before=fen_before,
                evaluation_before=before_text,
                evaluation_after=after_text,
                eval_loss_cp=loss,
                best_move=best_move,
                best_move_uci=pv[0].uci() if pv else "",
                principal_variation=principal_variation,
                classification=_classify_loss(loss),
            )
        )

    return GameAnalysis(
        headers=headers,
        moves=moves,
        critical_moves=top_critical_moves(moves, limit=critical_limit, focus_side=focus_side),
        focus_player=focus_player,
        focus_side=focus_side,
    )


def analyze_games(
    games: list[chess.pgn.Game],
    stockfish_path: str,
    depth: int,
    critical_limit: int = 3,
    focus_player: str | None = None,
) -> list[GameAnalysis]:
    engine_file = verify_stockfish_path(stockfish_path)

    try:
        with chess.engine.SimpleEngine.popen_uci(str(engine_file)) as engine:
            return [
                _analyze_single_game(
                    game,
                    engine,
                    depth=depth,
                    critical_limit=critical_limit,
                    focus_player=focus_player,
                )
                for game in games
            ]
    except (FileNotFoundError, OSError) as exc:
        raise FileNotFoundError(
            f"Could not start Stockfish at {engine_file}.\n"
            "Make sure the file exists and is a local executable."
        ) from exc
