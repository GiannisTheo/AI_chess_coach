# stockfish-coach

`stockfish-coach` is a minimal Python CLI that:

1. Reads one PGN with `python-chess`
2. Analyzes every move with a local Stockfish binary
3. Picks the top 3 critical moves
4. Uses LangChain only for the final coaching write-up
5. Writes a PDF report to `report.pdf`

## Files

- `main.py`: CLI entrypoint
- `chess_analysis.py`: PGN parsing, Stockfish analysis, move classification
- `coach_prompt.py`: final LangChain prompt and LLM call
- `sample_game.pgn`: example PGN

## Install

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Create a `.env` file in the project root for the final coaching step:

```bash
OPENAI_API_KEY=your_key_here
```

## Run

```bash
python3 main.py \
  --pgn sample_game.pgn \
  --depth 12 \
  --output report.pdf
```

Optional:

- `--stockfish-path /path/to/stockfish`
- `--model gpt-4o-mini`

## Notes

- Stockfish defaults to `/usr/games/stockfish`, which matches the common Ubuntu/WSL install path.
- Stockfish must be a local executable file.
- If the Stockfish path is wrong, the CLI exits with a clear error.
- The PDF includes a board diagram for each critical position before the move was played.
- The LLM does not calculate chess. It only explains the Stockfish data that the script provides.
