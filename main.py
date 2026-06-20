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


def load_source_games(args: argparse.Namespace):
    if args.pgn:
        if args.lichess_time_control:
            raise ValueError("--lichess-time-control can only be used with --lichess-user.")
        return load_games_from_pgn_file(args.pgn), "Stockfish Coach Report", None
    games = fetch_lichess_games(args.lichess_user, args.max_games, time_control=args.lichess_time_control)
    title = f"Lichess Report for {args.lichess_user} (last {args.max_games} games)"
    if args.lichess_time_control:
        title = f"{title}, {args.lichess_time_control}"
    return games, title, args.lichess_user


def main() -> None:
    load_dotenv()
    args = parse_args()

    try:
        if not os.environ.get("OPENAI_API_KEY"):
            raise ValueError("OPENAI_API_KEY is not set. Add it to .env or export it in your shell.")
        games, report_title, focus_player = load_source_games(args)
        game_reports = analyze_games(
            games,
            args.stockfish_path,
            args.depth,
            critical_limit=3,
            focus_player=focus_player,
        )
        attach_coaching_comments(game_reports, args.model)
    except FileNotFoundError as exc:
        raise SystemExit(f"Error: {exc}")
    except ValueError as exc:
        raise SystemExit(f"Error: {exc}")
    except Exception as exc:
        raise SystemExit(f"Error: {exc}")

    output_path = Path(args.output)
    if output_path.suffix.lower() != ".pdf":
        raise SystemExit("Error: Output file must end with .pdf")
    build_pdf_report(output_path, report_title, game_reports)
    print(f"Wrote report to {output_path}")


if __name__ == "__main__":
    main()
