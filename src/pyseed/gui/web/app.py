"""Minimal Streamlit web app (enabled by gui.web; served through a container)."""

from __future__ import annotations


def main() -> None:
    import streamlit as st

    st.set_page_config(page_title="Project web", layout="wide")
    st.title("Project web interface")
    value = st.slider("Sample value", min_value=0, max_value=10, value=3)
    st.write(f"Sample value squared: {value * value}")


if __name__ == "__main__":
    main()
