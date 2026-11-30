"""Erstellen von Matplotlib-Figures aus DataFrames (backend-unabhängig)."""

from __future__ import annotations

import pandas as pd
from matplotlib.axes import Axes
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


def add_click_marker(ax: Axes, x: float, y: float, color: str = "red"):
    """Setzt einen Punkt-Marker mit Koordinaten-Anzeige auf der Achse."""
    (line,) = ax.plot(
        [x], [y], marker="o", color=color, markersize=8, linestyle="None", zorder=5
    )
    annotation = ax.annotate(
        f"({x:.6g}, {y:.6g})",
        xy=(x, y),
        xytext=(10, 10),
        textcoords="offset points",
        bbox={"boxstyle": "round,pad=0.3", "fc": "yellow", "ec": color, "alpha": 0.9},
        zorder=6,
    )
    return line, annotation
