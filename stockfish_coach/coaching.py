from __future__ import annotations

import json
from dataclasses import asdict

from langchain_core.prompts import ChatPromptTemplate
from langchain_openai import ChatOpenAI

from stockfish_coach.models import GameAnalysis


PROMPT = ChatPromptTemplate.from_messages(
    [
        (
            "system",
            "You are a chess coach. Explain the supplied Stockfish analysis in plain English. "
            "Do not calculate new chess lines. Do not invent evaluations or best moves. "
            "Only explain the provided engine data and give practical advice. "
            "Keep the comments compact and beginner-friendly. "
            "Return valid JSON only.",
        ),
        (
            "human",
            "Game headers:\n{headers}\n\n"
            "Player of interest: {focus_player}\n"
            "Player side: {focus_side}\n\n"
            "Critical moves:\n{critical_moves}\n\n"
            "Return a JSON object with this shape only:\n"
            "{{\n"
            '  "comments": [\n'
            '    {{\n'
            '      "move_number": 12,\n'
            '      "side": "White",\n'
            '      "comment": "Two or three short sentences."\n'
            "    }}\n"
            "  ]\n"
            "}}\n\n"
            "Write one short comment for each critical move. "
            "Treat the player of interest as the perspective for the advice. "
            "Each comment should explain what the engine data says, why the moment matters for that player, "
            "and one practical training takeaway. "
            "Do not do fresh chess analysis.",
        ),
    ]
)


def _parse_json_response(text: str) -> dict:
    cleaned = text.strip()
    if cleaned.startswith("```"):
        cleaned = cleaned.strip("`")
        if cleaned.startswith("json"):
            cleaned = cleaned[4:]
        cleaned = cleaned.strip()
    return json.loads(cleaned)


def generate_coaching_comments(game_report: GameAnalysis, model: str) -> dict[tuple[int, str], str]:
    llm = ChatOpenAI(model=model, temperature=0)
    chain = PROMPT | llm
    response = chain.invoke(
        {
            "headers": json.dumps(game_report.headers, indent=2),
            "focus_player": game_report.focus_player or "None",
            "focus_side": game_report.focus_side or "None",
            "critical_moves": json.dumps([asdict(move) for move in game_report.critical_moves], indent=2),
        }
    )
    payload = _parse_json_response(response.content)
    comments = {}
    for item in payload.get("comments", []):
        move_number = item.get("move_number")
        side = item.get("side")
        comment = item.get("comment", "").strip()
        if isinstance(move_number, int) and isinstance(side, str) and comment:
            comments[(move_number, side)] = comment
    return comments


def attach_coaching_comments(game_reports: list[GameAnalysis], model: str) -> list[GameAnalysis]:
    for report in game_reports:
        report.coach_comments = generate_coaching_comments(report, model)
    return game_reports
