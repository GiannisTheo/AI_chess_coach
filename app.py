from __future__ import annotations

import base64
from pathlib import Path

import streamlit as st

from main import generate_report
from stockfish_coach.game_sources import LICHESS_TIME_CONTROLS


def render_pdf(pdf_path: Path) -> None:
    pdf_bytes = pdf_path.read_bytes()
    pdf_base64 = base64.b64encode(pdf_bytes).decode("utf-8")
    iframe = (
        f'<iframe src="data:application/pdf;base64,{pdf_base64}" '
        'width="100%" height="900" type="application/pdf"></iframe>'
    )
    st.markdown(iframe, unsafe_allow_html=True)
    st.download_button(
        "Download report",
        data=pdf_bytes,
        file_name=pdf_path.name,
        mime="application/pdf",
    )


def main() -> None:
    st.set_page_config(page_title="Stockfish Coach", layout="wide")
    st.title("Stockfish Coach")

    with st.form("report-form"):
        lichess_user = st.text_input("Lichess account")
        max_games = st.number_input("Last K games", min_value=1, max_value=50, value=3, step=1)
        time_control = st.selectbox("Time format", ["Any", *LICHESS_TIME_CONTROLS], index=1)
        depth = st.number_input("Stockfish depth", min_value=1, max_value=30, value=12, step=1)
        submitted = st.form_submit_button("Generate report")

    if not submitted:
        return

    if not lichess_user.strip():
        st.error("Please enter a Lichess account.")
        return

    output_path = Path("report.pdf")
    selected_time_control = None if time_control == "Any" else time_control

    try:
        with st.spinner("Generating report..."):
            report_path = generate_report(
                lichess_user=lichess_user.strip(),
                max_games=int(max_games),
                lichess_time_control=selected_time_control,
                depth=int(depth),
                output=str(output_path),
            )
    except Exception as exc:
        st.error(str(exc))
        return

    st.success(f"Generated {report_path}")
    render_pdf(report_path)


if __name__ == "__main__":
    main()
