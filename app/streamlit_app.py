"""DRUG DISCOVERY AI - application entry point.

Run with:
    streamlit run app/streamlit_app.py

Navigation is declared explicitly so every page lives in app/pages/ with a stable
title and icon, independent of the file name.
"""
from __future__ import annotations

import sys
from pathlib import Path

import streamlit as st

APP_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = APP_DIR.parent
for path in (str(PROJECT_ROOT), str(APP_DIR)):
    if path not in sys.path:
        sys.path.insert(0, path)

st.set_page_config(
    page_title="Drug Discovery AI",
    page_icon="🧪",
    layout="wide",
    initial_sidebar_state="expanded",
)

PAGES = [
    st.Page(APP_DIR / "pages" / "01_Dashboard.py", title="Dashboard", icon="📊", default=True),
    st.Page(APP_DIR / "pages" / "02_Single_Prediction.py", title="Single Prediction", icon="🔬"),
    st.Page(APP_DIR / "pages" / "03_Batch_Screening.py", title="Batch Screening", icon="📁"),
    st.Page(APP_DIR / "pages" / "04_Molecular_Visualization.py", title="Molecular Visualization", icon="🧬"),
    st.Page(APP_DIR / "pages" / "05_Candidate_Ranking.py", title="Candidate Ranking", icon="🏆"),
    st.Page(APP_DIR / "pages" / "06_Model_Performance.py", title="Model Performance", icon="📈"),
    st.Page(APP_DIR / "pages" / "07_About.py", title="About", icon="ℹ️"),
]

navigation = st.navigation(PAGES)
navigation.run()
