# stockfish-coach

`stockfish-coach` is a small Python CLI that:

1. Loads games from a PGN file or from a public Lichess username
2. Analyzes every move with a local Stockfish binary
3. Picks the top 3 critical moves per game
4. Uses LangChain only for the final coaching comments
5. Writes a PDF report to `report.pdf`
6. Can also run a minimal Streamlit UI for Lichess-based reports

## Files

- `main.py`: CLI entrypoint
- `app.py`: minimal Streamlit UI
- `stockfish_coach/game_sources.py`: PGN and Lichess loaders
- `stockfish_coach/analysis.py`: Stockfish analysis and move classification
- `stockfish_coach/coaching.py`: final LangChain prompt and LLM call
- `stockfish_coach/reporting.py`: PDF report rendering
- `sample_game.pgn`: example PGN

## Install

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Create a `.env` file in the project root for the final coaching step:

```bash
OPENAI_API_KEY=your_key_here
```

The CLI loads `.env` automatically with `load_dotenv()`.

## Run

Analyze one PGN file:

```bash
python3 main.py --pgn sample_game.pgn --depth 12 --output report.pdf
```

Analyze the last `K` public Lichess games for a user:

```bash
python3 main.py --lichess-user MagnusCarlsen --max-games 3 --depth 12 --output report.pdf
```

Analyze only blitz, bullet, rapid, or classical Lichess games:

```bash
python3 main.py --lichess-user MagnusCarlsen --max-games 3 --lichess-time-control blitz --depth 12 --output report.pdf
```

Optional:

- `--stockfish-path /path/to/stockfish`
- `--model gpt-4o-mini`

## UI

Run the minimal Streamlit app:

```bash
streamlit run app.py
```

The UI lets you enter:

- Lichess account
- Number of recent games
- Time format
- Stockfish depth

It then generates and displays the PDF report in the browser.

## Notes

- Lichess fetching uses the public user games export endpoint and only needs a username for public games.
- `--lichess-time-control` maps to the Lichess `perfType` filter and supports `bullet`, `blitz`, `rapid`, and `classical`.
- For Lichess reports, critical moments are selected only from the target user's own moves, not the opponent's.
- Stockfish defaults to `/usr/games/stockfish`, which matches the common Ubuntu/WSL install path.
- Stockfish must be a local executable file.
- `--pgn` and `--lichess-user` are mutually exclusive.
- If the Stockfish path is wrong, the CLI exits with a clear error.
- The PDF includes a board diagram for each critical position before the move was played.
- The LLM does not calculate chess. It only explains the Stockfish data that the script provides.
