from __future__ import annotations

import io
from pathlib import Path
from xml.sax.saxutils import escape

import chess
import chess.svg
from reportlab.graphics import renderPDF
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import Flowable, PageBreak, Paragraph, SimpleDocTemplate, Spacer
from svglib.svglib import svg2rlg

from stockfish_coach.models import GameAnalysis, MoveAnalysis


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


def _game_summary(index: int, total: int, headers: dict[str, str]) -> str:
    return (
        f"Game {index} of {total}: "
        f"{headers.get('White', 'Unknown')} vs {headers.get('Black', 'Unknown')} | "
        f"Result: {headers.get('Result', 'Unknown')} | "
        f"Event: {headers.get('Event', 'Unknown')}"
    )


def _critical_section_title(report: GameAnalysis) -> str:
    if report.focus_player:
        return f"Top 3 Critical Moments for {report.focus_player}"
    return "Top 3 Critical Moves"


def _append_move(story: list, move: MoveAnalysis, coach_comments: dict[tuple[int, str], str], styles) -> None:
    story.extend(
        [
            Paragraph(escape(f"Move {move.move_number} {move.side}: {move.san_move}"), styles["MoveTitle"]),
            _build_board_diagram(move.fen_before, move.best_move_uci),
            Spacer(1, 0.08 * inch),
            Paragraph(escape(f"Classification: {move.classification}"), styles["BodyText"]),
            Paragraph(escape(f"Eval loss: {move.eval_loss_cp} cp"), styles["BodyText"]),
            Paragraph(escape(f"Evaluation before: {move.evaluation_before}"), styles["BodyText"]),
            Paragraph(escape(f"Evaluation after: {move.evaluation_after}"), styles["BodyText"]),
            Paragraph(escape(f"Stockfish best move: {move.best_move}"), styles["BodyText"]),
            Paragraph(escape(f"Principal variation: {move.principal_variation}"), styles["BodyText"]),
            Spacer(1, 0.05 * inch),
            Paragraph("Coach comment", styles["MoveTitle"]),
            Paragraph(
                escape(
                    coach_comments.get(
                        (move.move_number, move.side),
                        "No coach comment was generated for this move.",
                    )
                ),
                styles["BodyText"],
            ),
            Spacer(1, 0.2 * inch),
        ]
    )


def build_pdf_report(output_path: Path, report_title: str, game_reports: list[GameAnalysis]) -> None:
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
        Paragraph(escape(report_title), styles["Title"]),
        Spacer(1, 0.15 * inch),
    ]

    total_games = len(game_reports)
    for index, report in enumerate(game_reports, start=1):
        if index > 1:
            story.append(PageBreak())

        story.extend(
            [
                Paragraph(escape(_game_summary(index, total_games, report.headers)), styles["BodyText"]),
                Spacer(1, 0.15 * inch),
                Paragraph(escape(_critical_section_title(report)), styles["SectionTitle"]),
            ]
        )

        for move in report.critical_moves:
            _append_move(story, move, report.coach_comments, styles)

    doc.build(story)
