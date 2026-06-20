from __future__ import annotations

import json

from langchain_core.prompts import ChatPromptTemplate
from langchain_openai import ChatOpenAI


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
            "Each comment should explain what the engine data says, why the moment matters, "
            "and one practical training takeaway. "
            "Do not do fresh chess analysis.",
        ),
    ]
)


def generate_coaching_comments(headers: dict, critical_moves: list[dict], model: str) -> dict[tuple[int, str], str]:
    llm = ChatOpenAI(model=model, temperature=0)
    chain = PROMPT | llm
    response = chain.invoke(
        {
            "headers": json.dumps(headers, indent=2),
            "critical_moves": json.dumps(critical_moves, indent=2),
        }
    )
    payload = json.loads(response.content)
    comments = {}
    for item in payload.get("comments", []):
        move_number = item.get("move_number")
        side = item.get("side")
        comment = item.get("comment", "").strip()
        if isinstance(move_number, int) and isinstance(side, str) and comment:
            comments[(move_number, side)] = comment
    return comments
