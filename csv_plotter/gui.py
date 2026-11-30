"""Tkinter-Oberfläche der CSV-Plot-App."""

from __future__ import annotations

import tkinter as tk
from tkinter import filedialog, messagebox, ttk

import pandas as pd
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg, NavigationToolbar2Tk
from matplotlib.figure import Figure

from .data import column_names, load_csv, numeric_columns, prepare_xy
from .plotting import PLOT_TYPES, create_figure

PREVIEW_ROWS = 100
MAX_CELL_LENGTH = 40


class CsvPlotterApp(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("CSV Plotter")
        self.geometry("1100x700")
        self.df: pd.DataFrame | None = None
        self.current_figure: Figure | None = None
        self._canvas: FigureCanvasTkAgg | None = None
        self._toolbar: NavigationToolbar2Tk | None = None
        self._build_widgets()

    def _build_widgets(self) -> None:
        top = ttk.Frame(self, padding=8)
        top.pack(side=tk.TOP, fill=tk.X)
        ttk.Button(top, text="CSV-Datei öffnen …", command=self.open_csv).pack(side=tk.LEFT)
        self.file_label = ttk.Label(top, text="Keine Datei geladen")
        self.file_label.pack(side=tk.LEFT, padx=10)
        self.save_button = ttk.Button(
            top, text="Plot als PNG speichern …", command=self.save_png, state=tk.DISABLED
        )
        self.save_button.pack(side=tk.RIGHT)

        paned = ttk.PanedWindow(self, orient=tk.HORIZONTAL)
        paned.pack(fill=tk.BOTH, expand=True, padx=8, pady=4)

        left = ttk.Frame(paned)
        paned.add(left, weight=1)
        ttk.Label(left, text="Datenvorschau").pack(anchor=tk.W)
        self.tree = ttk.Treeview(left, show="headings")
        vsb = ttk.Scrollbar(left, orient=tk.VERTICAL, command=self.tree.yview)
        self.tree.configure(yscrollcommand=vsb.set)
        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        vsb.pack(side=tk.RIGHT, fill=tk.Y)

        right = ttk.Frame(paned)
        paned.add(right, weight=3)

        controls = ttk.LabelFrame(right, text="Plot-Einstellungen", padding=8)
        controls.pack(fill=tk.X)
        ttk.Label(controls, text="X-Achse:").grid(row=0, column=0, sticky=tk.W)
        self.x_combo = ttk.Combobox(controls, state="readonly")
        self.x_combo.grid(row=0, column=1, sticky=tk.EW, padx=4)
        ttk.Label(controls, text="Y-Achse:").grid(row=0, column=2, sticky=tk.W)
        self.y_combo = ttk.Combobox(controls, state="readonly")
        self.y_combo.grid(row=0, column=3, sticky=tk.EW, padx=4)
        ttk.Label(controls, text="Plot-Typ:").grid(row=1, column=0, sticky=tk.W)
        self.type_combo = ttk.Combobox(controls, state="readonly", values=list(PLOT_TYPES.values()))
        self.type_combo.grid(row=1, column=1, sticky=tk.EW, padx=4)
        self.type_combo.set(next(iter(PLOT_TYPES.values())))
        ttk.Label(controls, text="Titel:").grid(row=1, column=2, sticky=tk.W)
        self.title_entry = ttk.Entry(controls)
        self.title_entry.grid(row=1, column=3, sticky=tk.EW, padx=4)
        ttk.Button(controls, text="Plot erstellen", command=self.update_plot).grid(
            row=2, column=0, columnspan=4, pady=6
        )
        controls.columnconfigure(1, weight=1)
        controls.columnconfigure(3, weight=1)

        self.canvas_frame = ttk.Frame(right)
        self.canvas_frame.pack(fill=tk.BOTH, expand=True)

        self.status = ttk.Label(self, text="Bereit", anchor=tk.W, padding=4)
        self.status.pack(side=tk.BOTTOM, fill=tk.X)

    def open_csv(self) -> None:
        path = filedialog.askopenfilename(
            title="CSV-Datei öffnen",
            filetypes=[("CSV-Dateien", "*.csv"), ("Alle Dateien", "*.*")],
        )
        if not path:
            return
        try:
            df = load_csv(path)
        except Exception as exc:
            messagebox.showerror("Fehler beim Lesen", str(exc))
            return
        self.df = df
        self.file_label.config(text=path)
        self._fill_preview(df)
        self._fill_column_selectors(df)
        self.status.config(
            text=f"{len(df)} Zeilen, {len(df.columns)} Spalten geladen: {path}"
        )

    def _fill_preview(self, df: pd.DataFrame) -> None:
        self.tree.delete(*self.tree.get_children())
        cols = column_names(df)
        self.tree.configure(columns=cols)
        for col in cols:
            self.tree.heading(col, text=col)
            self.tree.column(col, width=110, stretch=True)
        for _, row in df.head(PREVIEW_ROWS).iterrows():
            values = [self._format_cell(v) for v in row.tolist()]
            self.tree.insert("", tk.END, values=values)

    @staticmethod
    def _format_cell(value: object) -> str:
        text = str(value)
        if len(text) > MAX_CELL_LENGTH:
            text = text[: MAX_CELL_LENGTH - 1] + "…"
        return text

    def _fill_column_selectors(self, df: pd.DataFrame) -> None:
        cols = column_names(df)
        numerics = numeric_columns(df)
        self.x_combo.configure(values=cols)
        self.y_combo.configure(values=cols)
        self.x_combo.set(cols[0])
        default_y = next((c for c in numerics if c != cols[0]), cols[-1])
        self.y_combo.set(default_y)

    def update_plot(self) -> None:
        if self.df is None:
            messagebox.showinfo("Keine Daten", "Bitte zuerst eine CSV-Datei öffnen.")
            return
        x_col = self.x_combo.get()
        y_col = self.y_combo.get()
        if not x_col:
            messagebox.showinfo("Fehlende Auswahl", "Bitte eine Spalte für die X-Achse wählen.")
            return
        type_label = self.type_combo.get() or next(iter(PLOT_TYPES.values()))
        plot_type = next(k for k, v in PLOT_TYPES.items() if v == type_label)
        use_y = plot_type != "histogramm"
        y_for_plot = y_col if use_y else None
        try:
            data = prepare_xy(
                self.df, x_col, y_for_plot, sort_by_x=(plot_type == "linie")
            )
            fig = create_figure(
                data,
                x_col,
                y_for_plot,
                plot_type=plot_type,
                title=self.title_entry.get().strip(),
            )
        except Exception as exc:
            messagebox.showerror("Fehler beim Plotten", str(exc))
            return
        self._show_figure(fig)
        self.current_figure = fig
        self.save_button.config(state=tk.NORMAL)
        self.status.config(text=f"{len(data)} Datenpunkte als '{type_label}' geplottet.")

    def _show_figure(self, fig: Figure) -> None:
        if self._toolbar is not None:
            self._toolbar.destroy()
        if self._canvas is not None:
            self._canvas.get_tk_widget().destroy()
        self._canvas = FigureCanvasTkAgg(fig, master=self.canvas_frame)
        self._canvas.draw()
        self._canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)
        self._toolbar = NavigationToolbar2Tk(self._canvas, self.canvas_frame)
        self._toolbar.update()

    def save_png(self) -> None:
        if self.current_figure is None:
            return
        path = filedialog.asksaveasfilename(
            title="Plot speichern",
            defaultextension=".png",
            filetypes=[("PNG-Bild", "*.png"), ("Alle Dateien", "*.*")],
        )
        if not path:
            return
        try:
            self.current_figure.savefig(path, dpi=150)
        except Exception as exc:
            messagebox.showerror("Fehler beim Speichern", str(exc))
            return
        self.status.config(text=f"Plot gespeichert unter: {path}")


def main() -> None:
    app = CsvPlotterApp()
    app.mainloop()
