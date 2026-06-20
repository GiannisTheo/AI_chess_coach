from __future__ import annotations

import os
from dataclasses import asdict, dataclass
from pathlib import Path

import chess
import chess.engine
import chess.pgn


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


def analyze_game(pgn_path: str, stockfish_path: str, depth: int) -> tuple[dict, list[dict]]:
    pgn_file = Path(pgn_path)
    engine_file = Path(stockfish_path)

    if not pgn_file.exists():
        raise FileNotFoundError(f"PGN file not found: {pgn_file}")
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

    with pgn_file.open(encoding="utf-8") as handle:
        game = chess.pgn.read_game(handle)

    if game is None:
        raise ValueError(f"No chess game found in PGN file: {pgn_file}")

    board = game.board()
    move_rows: list[dict] = []

    try:
        with chess.engine.SimpleEngine.popen_uci(str(engine_file)) as engine:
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

                move_rows.append(
                    asdict(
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
                )
    except (FileNotFoundError, OSError) as exc:
        raise FileNotFoundError(
            f"Could not start Stockfish at {engine_file}.\n"
            "Make sure the file exists and is a local executable."
        ) from exc

    headers = dict(game.headers)
    return headers, move_rows


def top_critical_moves(move_rows: list[dict], limit: int = 3) -> list[dict]:
    critical_rows = [row for row in move_rows if row["classification"] != "normal"]
    rows = critical_rows or move_rows
    return sorted(rows, key=lambda row: row["eval_loss_cp"], reverse=True)[:limit]
