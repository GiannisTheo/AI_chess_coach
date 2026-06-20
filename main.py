from __future__ import annotations

import argparse
import io
import os
from pathlib import Path
from xml.sax.saxutils import escape

import chess
import chess.svg
from reportlab.graphics import renderPDF
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import Flowable, Paragraph, SimpleDocTemplate, Spacer
from svglib.svglib import svg2rlg

from chess_analysis import analyze_game, top_critical_moves
from coach_prompt import generate_coaching_comments


def load_env_file(env_path: str = ".env") -> None:
    path = Path(env_path)
    if not path.exists():
        return

    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip("'").strip('"')
        if key and key not in os.environ:
            os.environ[key] = value


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Analyze one PGN with Stockfish and write a coaching report.")
    parser.add_argument("--pgn", required=True, help="Path to a PGN file.")
    parser.add_argument(
        "--stockfish-path",
        default="/usr/games/stockfish",
        help="Path to a local Stockfish executable. Default: /usr/games/stockfish",
    )
    parser.add_argument("--depth", type=int, default=12, help="Stockfish search depth. Default: 12")
    parser.add_argument("--output", default="report.pdf", help="Output PDF path. Default: report.pdf")
    parser.add_argument("--model", default="gpt-4o-mini", help="LLM model name for LangChain. Default: gpt-4o-mini")
    return parser.parse_args()


class SvgDrawing(Flowable):
    def __init__(self, drawing) -> None:
        super().__init__()
        self.drawing = drawing
        self.width = drawing.width
        self.height = drawing.height

    def wrap(self, avail_width, avail_height):
        return self.width, self.height

    def draw(self) -> None:
        renderPDF.draw(self.drawing, self.canv, 0, 0)


def _build_board_diagram(fen: str, best_move_uci: str) -> SvgDrawing:
    board = chess.Board(fen)
    arrows = []
    if best_move_uci:
        best_move = chess.Move.from_uci(best_move_uci)
        arrows.append(chess.svg.Arrow(best_move.from_square, best_move.to_square, color="#1f77b4"))
    svg = chess.svg.board(board=board, size=260, arrows=arrows)
    drawing = svg2rlg(io.BytesIO(svg.encode("utf-8")))
    if drawing is None:
        raise ValueError("Could not render a chess board diagram for the PDF report.")
    return SvgDrawing(drawing)


def _build_styles():
    styles = getSampleStyleSheet()
    styles.add(
        ParagraphStyle(
            name="SectionTitle",
            parent=styles["Heading2"],
            spaceAfter=10,
            textColor=HexColor("#1f2937"),
        )
    )
    styles.add(
        ParagraphStyle(
            name="MoveTitle",
            parent=styles["Heading3"],
            spaceAfter=8,
            textColor=HexColor("#111827"),
        )
    )
    styles["BodyText"].spaceAfter = 6
    return styles


def build_pdf_report(
    output_path: Path,
    headers: dict,
    critical_moves: list[dict],
    coaching_comments: dict[tuple[int, str], str],
) -> None:
    styles = _build_styles()
    doc = SimpleDocTemplate(
        str(output_path),
        pagesize=letter,
        leftMargin=0.7 * inch,
        rightMargin=0.7 * inch,
        topMargin=0.7 * inch,
        bottomMargin=0.7 * inch,
    )
    story = [
        Paragraph("Stockfish Coach Report", styles["Title"]),
        Spacer(1, 0.12 * inch),
        Paragraph(
            escape(
                f"White: {headers.get('White', 'Unknown')} | "
                f"Black: {headers.get('Black', 'Unknown')} | "
                f"Result: {headers.get('Result', 'Unknown')}"
            ),
            styles["BodyText"],
        ),
        Spacer(1, 0.18 * inch),
        Paragraph("Top 3 Critical Moves", styles["SectionTitle"]),
    ]

    for move in critical_moves:
        story.extend(
            [
                Paragraph(
                    escape(f"Move {move['move_number']} {move['side']}: {move['san_move']}"),
                    styles["MoveTitle"],
                ),
                _build_board_diagram(move["fen_before"], move["best_move_uci"]),
                Spacer(1, 0.1 * inch),
                Paragraph(escape(f"Classification: {move['classification']}"), styles["BodyText"]),
                Paragraph(escape(f"Eval loss: {move['eval_loss_cp']} cp"), styles["BodyText"]),
                Paragraph(escape(f"Evaluation before: {move['evaluation_before']}"), styles["BodyText"]),
                Paragraph(escape(f"Evaluation after: {move['evaluation_after']}"), styles["BodyText"]),
                Paragraph(escape(f"Stockfish best move: {move['best_move']}"), styles["BodyText"]),
                Paragraph(escape(f"Principal variation: {move['principal_variation']}"), styles["BodyText"]),
                Spacer(1, 0.05 * inch),
                Paragraph("Coach comment", styles["MoveTitle"]),
                Paragraph(
                    escape(
                        coaching_comments.get(
                            (move["move_number"], move["side"]),
                            "No coach comment was generated for this move.",
                        )
                    ),
                    styles["BodyText"],
                ),
                Spacer(1, 0.2 * inch),
            ]
        )

    doc.build(story)


def main() -> None:
    load_env_file()
    args = parse_args()

    try:
        if not os.environ.get("OPENAI_API_KEY"):
            raise ValueError("OPENAI_API_KEY is not set. Add it to .env or export it in your shell.")
        headers, move_rows = analyze_game(args.pgn, args.stockfish_path, args.depth)
        critical_moves = top_critical_moves(move_rows, limit=3)
        coaching_comments = generate_coaching_comments(headers, critical_moves, args.model)
    except FileNotFoundError as exc:
        raise SystemExit(f"Error: {exc}")
    except ValueError as exc:
        raise SystemExit(f"Error: {exc}")
    except Exception as exc:
        raise SystemExit(f"Error: {exc}")

    output_path = Path(args.output)
    if output_path.suffix.lower() != ".pdf":
        raise SystemExit("Error: Output file must end with .pdf")
    build_pdf_report(output_path, headers, critical_moves, coaching_comments)
    print(f"Wrote report to {output_path}")


if __name__ == "__main__":
    main()
