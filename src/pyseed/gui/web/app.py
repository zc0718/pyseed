"""Minimal independent Streamlit page skeleton (enabled by gui.web)."""

from __future__ import annotations


def main() -> None:
    import streamlit as st

    st.set_page_config(page_title="Project web", layout="wide")
    st.title("Project web interface")
    st.empty()


if __name__ == "__main__":
    main()
