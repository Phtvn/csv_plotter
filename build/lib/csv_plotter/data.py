"""Laden und Aufbereiten von CSV-Dateien."""

from __future__ import annotations

import csv

import pandas as pd


def _sniff_delimiter(path: str) -> str | None:
    try:
        with open(path, encoding="utf-8-sig", errors="replace", newline="") as f:
            sample = f.read(8192)
        return csv.Sniffer().sniff(sample).delimiter
    except (csv.Error, OSError):
        return None


def load_csv(path: str) -> pd.DataFrame:
    """Lädt eine CSV-Datei und probiert gängige Kodierungen und Trennzeichen."""
    candidates: list[dict] = []
    delimiter = _sniff_delimiter(path)
    if delimiter:
        decimal = "," if delimiter in (";", "\t") else "."
        candidates.append({"sep": delimiter, "decimal": decimal})
    candidates += [
        {"sep": ";", "decimal": ","},
        {"sep": ","},
        {"sep": "\t", "decimal": ","},
        {"sep": None, "engine": "python"},
    ]
    last_error: Exception | None = None
    for kwargs in candidates:
        for encoding in ("utf-8-sig", "latin-1"):
            try:
                df = pd.read_csv(path, encoding=encoding, **kwargs)
            except Exception as exc:
                last_error = exc
                continue
            if not df.empty and df.shape[1] > 0:
                return df
    raise ValueError(f"CSV-Datei konnte nicht gelesen werden: {last_error}")


def column_names(df: pd.DataFrame) -> list[str]:
    """Gibt die Spaltennamen als Strings zurück."""
    return [str(c) for c in df.columns]


def numeric_columns(df: pd.DataFrame) -> list[str]:
    """Gibt die Namen aller numerischen Spalten zurück."""
    return [str(c) for c in df.columns if pd.api.types.is_numeric_dtype(df[c])]


def prepare_xy(
    df: pd.DataFrame,
    x_col: str,
    y_col: str | None,
    sort_by_x: bool = False,
) -> pd.DataFrame:
    """Wählt die benötigten Spalten aus und entfernt Zeilen mit fehlenden Werten."""
    cols = [x_col] if y_col is None else [x_col, y_col]
    data = df[cols].dropna()
    if sort_by_x and y_col is not None and pd.api.types.is_numeric_dtype(data[x_col]):
        data = data.sort_values(x_col)
    return data
