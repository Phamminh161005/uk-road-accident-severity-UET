"""Cached loaders for pre-aggregated tables in data/processed/agg/ (built by src.etl.web_aggregates)."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import streamlit as st

AGG_DIR = Path(__file__).resolve().parents[2] / "data" / "processed" / "agg"


@st.cache_data(max_entries=48, show_spinner=False)
def _read(path: Path, modified_ns: int, size: int) -> pd.DataFrame:
    """Include the file version in the cache key when aggregates are regenerated."""
    return pd.read_parquet(path)


def load_aggregate(name: str) -> pd.DataFrame:
    path = AGG_DIR / f"{name}.parquet"
    try:
        version = path.stat()
        return _read(path, version.st_mtime_ns, version.st_size)
    except (OSError, ValueError):
        st.error(f"Không đọc được bảng {name}. Hãy kiểm tra tệp {path.name} trong thư mục data/processed/agg và tải lại trang.")
        st.stop()


def load_overview() -> pd.DataFrame:
    return load_aggregate("overview_monthly")
