"""Erstellen von Matplotlib-Figures aus DataFrames (backend-unabhängig)."""

from __future__ import annotations

import pandas as pd
from matplotlib.figure import Figure

PLOT_TYPES = {
    "linie": "Linienplot",
    "streu": "Streudiagramm",
    "balken": "Balkendiagramm",
    "histogramm": "Histogramm",
}


def create_figure(
    data: pd.DataFrame,
    x_col: str,
    y_col: str | None = None,
    plot_type: str = "linie",
    title: str = "",
    xlabel: str | None = None,
    ylabel: str | None = None,
    bins: int = 20,
) -> Figure:
    """Erzeugt eine Figure für den gewünschten Plot-Typ."""
    if plot_type not in PLOT_TYPES:
        raise ValueError(f"Unbekannter Plot-Typ: {plot_type}")

    fig = Figure(figsize=(7.5, 4.8), dpi=100)
    ax = fig.add_subplot(111)

    if plot_type == "histogramm":
        values = pd.to_numeric(data[x_col], errors="coerce").dropna()
        if values.empty:
            raise ValueError(f"Spalte '{x_col}' enthält keine numerischen Werte.")
        ax.hist(values, bins=bins)
        ylabel = ylabel or "Häufigkeit"
    else:
        if not y_col:
            raise ValueError("Bitte eine Spalte für die Y-Achse auswählen.")
        if plot_type == "linie":
            ax.plot(data[x_col], data[y_col], marker="o", linestyle="-")
        elif plot_type == "streu":
            ax.scatter(data[x_col], data[y_col])
        elif plot_type == "balken":
            ax.bar(data[x_col].astype(str), data[y_col])
        ylabel = ylabel or y_col

    ax.set_xlabel(xlabel or x_col)
    ax.set_ylabel(ylabel)
    if title:
        ax.set_title(title)
    fig.tight_layout()
    return fig
