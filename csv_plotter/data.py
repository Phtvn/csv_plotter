"""Laden und Aufbereiten von CSV-Dateien."""

from __future__ import annotations

import csv

import pandas as pd

SEPARATOR_OPTIONS = [
    ("auto", "Automatisch erkennen"),
    (";", "Semikolon (;)"),
    (",", "Komma (,)"),
    ("tab", "Tabulator"),
    ("|", "Pipe (|)"),
    (":", "Doppelpunkt (:)"),
]
SEPARATOR_VALUES = {"auto": None, ";": ";", ",": ",", "tab": "\t", "|": "|", ":": ":"}

DECIMAL_OPTIONS = [
    ("auto", "Automatisch"),
    (".", "Punkt (.)"),
    (",", "Komma (,)"),
]
DECIMAL_VALUES = {"auto": None, ".": ".", ",": ","}


def _sniff_delimiter(path: str) -> str | None:
    try:
        with open(path, encoding="utf-8-sig", errors="replace", newline="") as f:
            sample = f.read(8192)
        return csv.Sniffer().sniff(sample).delimiter
    except (csv.Error, OSError):
        return None


def _normalize(value, mapping):
    return mapping.get(value, value)


def _build_candidates(path: str, sep, decimal) -> list[dict]:
    sep = _normalize(sep, SEPARATOR_VALUES)
    decimal = _normalize(decimal, DECIMAL_VALUES)
    if sep is not None:
        dec = decimal if decimal is not None else ("," if sep in (";", "\t") else ".")
        return [{"sep": sep, "decimal": dec}]
    candidates: list[dict] = []
    sniffed = _sniff_delimiter(path)
    if sniffed:
        dec = decimal if decimal is not None else ("," if sniffed in (";", "\t") else ".")
        candidates.append({"sep": sniffed, "decimal": dec})
    if decimal is not None:
        candidates.append({"sep": None, "engine": "python", "decimal": decimal})
    candidates += [
        {"sep": ";", "decimal": ","},
        {"sep": ","},
        {"sep": "\t", "decimal": ","},
        {"sep": None, "engine": "python"},
    ]
    seen = set()
    unique = []
    for candidate in candidates:
        key = tuple(sorted(candidate.items()))
        if key not in seen:
            seen.add(key)
            unique.append(candidate)
    return unique


def load_csv(
    path: str,
    skiprows: int = 0,
    sep: str = "auto",
    decimal: str = "auto",
    nrows: int | None = None,
) -> pd.DataFrame:
    """Lädt eine CSV-Datei.

    sep/decimal akzeptieren die Schlüssel aus SEPARATOR_OPTIONS/DECIMAL_OPTIONS
    oder ein rohes Zeichen; "auto" aktiviert die automatische Erkennung.
    """
    candidates = _build_candidates(path, sep, decimal)
    last_error: Exception | None = None
    for kwargs in candidates:
        for encoding in ("utf-8-sig", "latin-1"):
            try:
                df = pd.read_csv(
                    path, encoding=encoding, skiprows=skiprows, nrows=nrows, **kwargs
                )
            except Exception as exc:
                last_error = exc
                continue
            if not df.empty and df.shape[1] > 0:
                return df
    raise ValueError(
        f"CSV-Datei konnte nicht gelesen werden "
        f"(skiprows={skiprows}, sep={sep!r}, decimal={decimal!r}): {last_error}"
    )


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
