from __future__ import annotations

import io
from pathlib import Path

import chess.pgn
import requests


LICHESS_EXPORT_URL = "https://lichess.org/api/games/user/{username}"
LICHESS_TIME_CONTROLS = ("bullet", "blitz", "rapid", "classical")


def _read_games(handle) -> list[chess.pgn.Game]:
    games = []
    while True:
        game = chess.pgn.read_game(handle)
        if game is None:
            break
        games.append(game)
    return games


def load_games_from_pgn_file(pgn_path: str) -> list[chess.pgn.Game]:
    path = Path(pgn_path)
    if not path.exists():
        raise FileNotFoundError(f"PGN file not found: {path}")

    with path.open(encoding="utf-8") as handle:
        games = _read_games(handle)

    if not games:
        raise ValueError(f"No chess games found in PGN file: {path}")
    return games


def fetch_lichess_games(
    username: str,
    max_games: int,
    time_control: str | None = None,
    timeout: int = 30,
) -> list[chess.pgn.Game]:
    if not username.strip():
        raise ValueError("Lichess username cannot be empty.")
    if max_games <= 0:
        raise ValueError("--max-games must be greater than 0.")
    if time_control is not None and time_control not in LICHESS_TIME_CONTROLS:
        raise ValueError(
            f"Unsupported Lichess time control: {time_control}. "
            f"Choose one of: {', '.join(LICHESS_TIME_CONTROLS)}"
        )

    params = {
        "max": max_games,
        "moves": "true",
        "tags": "true",
        "opening": "true",
        "finished": "true",
    }
    if time_control:
        params["perfType"] = time_control

    response = requests.get(
        LICHESS_EXPORT_URL.format(username=username),
        params=params,
        headers={
            "Accept": "application/x-chess-pgn",
            "User-Agent": "stockfish-coach/0.1",
        },
        timeout=timeout,
    )

    if response.status_code == 404:
        raise ValueError(f"Lichess user not found: {username}")
    if response.status_code == 429:
        raise ValueError("Lichess rate limit hit. Wait a minute and try again.")
    response.raise_for_status()

    games = _read_games(io.StringIO(response.text))
    if not games:
        raise ValueError(f"No games returned by Lichess for user: {username}")
    return games
