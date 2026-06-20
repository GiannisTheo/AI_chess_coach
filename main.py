from __future__ import annotations

import argparse
import os
from pathlib import Path

from dotenv import load_dotenv
from stockfish_coach.analysis import analyze_games
from stockfish_coach.coaching import attach_coaching_comments
from stockfish_coach.game_sources import LICHESS_TIME_CONTROLS, fetch_lichess_games, load_games_from_pgn_file
from stockfish_coach.reporting import build_pdf_report


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Analyze one PGN with Stockfish and write a coaching report.")
    source_group = parser.add_mutually_exclusive_group(required=True)
    source_group.add_argument("--pgn", help="Path to a PGN file.")
    source_group.add_argument("--lichess-user", help="Lichess username to analyze.")
    parser.add_argument(
        "--max-games",
        type=int,
        default=1,
        help="Number of recent Lichess games to analyze. Used with --lichess-user. Default: 1",
    )
    parser.add_argument(
        "--lichess-time-control",
        choices=LICHESS_TIME_CONTROLS,
        help="Filter Lichess games by time control. Choices: bullet, blitz, rapid, classical.",
    )
    parser.add_argument(
        "--stockfish-path",
        default="/usr/games/stockfish",
        help="Path to a local Stockfish executable. Default: /usr/games/stockfish",
    )
    parser.add_argument("--depth", type=int, default=12, help="Stockfish search depth. Default: 12")
    parser.add_argument("--output", default="report.pdf", help="Output PDF path. Default: report.pdf")
    parser.add_argument("--model", default="gpt-4o-mini", help="LLM model name for LangChain. Default: gpt-4o-mini")
    return parser.parse_args()


def load_source_games(
    *,
    pgn: str | None = None,
    lichess_user: str | None = None,
    max_games: int = 1,
    lichess_time_control: str | None = None,
):
    if pgn and lichess_user:
        raise ValueError("Choose only one source: --pgn or --lichess-user.")
    if not pgn and not lichess_user:
        raise ValueError("You must provide either --pgn or --lichess-user.")

    if pgn:
        if lichess_time_control:
            raise ValueError("--lichess-time-control can only be used with --lichess-user.")
        return load_games_from_pgn_file(pgn), "Stockfish Coach Report", None

    games = fetch_lichess_games(lichess_user, max_games, time_control=lichess_time_control)
    title = f"Lichess Report for {lichess_user} (last {max_games} games)"
    if lichess_time_control:
        title = f"{title}, {lichess_time_control}"
    return games, title, lichess_user


def generate_report(
    *,
    pgn: str | None = None,
    lichess_user: str | None = None,
    max_games: int = 1,
    lichess_time_control: str | None = None,
    stockfish_path: str = "/usr/games/stockfish",
    depth: int = 12,
    output: str = "report.pdf",
    model: str = "gpt-4o-mini",
) -> Path:
    load_dotenv()

    if not os.environ.get("OPENAI_API_KEY"):
        raise ValueError("OPENAI_API_KEY is not set. Add it to .env or export it in your shell.")

    games, report_title, focus_player = load_source_games(
        pgn=pgn,
        lichess_user=lichess_user,
        max_games=max_games,
        lichess_time_control=lichess_time_control,
    )
    game_reports = analyze_games(
        games,
        stockfish_path,
        depth,
        critical_limit=3,
        focus_player=focus_player,
    )
    attach_coaching_comments(game_reports, model)

    output_path = Path(output)
    if output_path.suffix.lower() != ".pdf":
        raise ValueError("Output file must end with .pdf")
    build_pdf_report(output_path, report_title, game_reports)
    return output_path


def main() -> None:
    args = parse_args()

    try:
        output_path = generate_report(
            pgn=args.pgn,
            lichess_user=args.lichess_user,
            max_games=args.max_games,
            lichess_time_control=args.lichess_time_control,
            stockfish_path=args.stockfish_path,
            depth=args.depth,
            output=args.output,
            model=args.model,
        )
    except FileNotFoundError as exc:
        raise SystemExit(f"Error: {exc}")
    except ValueError as exc:
        raise SystemExit(f"Error: {exc}")
    except Exception as exc:
        raise SystemExit(f"Error: {exc}")

    print(f"Wrote report to {output_path}")


if __name__ == "__main__":
    main()
