"""Tkinter-Oberfläche der CSV-Plot-App."""

from __future__ import annotations

import tkinter as tk
from tkinter import filedialog, messagebox, ttk

import pandas as pd
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg, NavigationToolbar2Tk
from matplotlib.figure import Figure

from .data import (
    DECIMAL_OPTIONS,
    SEPARATOR_OPTIONS,
    column_names,
    load_csv,
    numeric_columns,
    prepare_xy,
)
from .plotting import PLOT_TYPES, add_click_marker, create_figure

PREVIEW_ROWS = 100
MAX_CELL_LENGTH = 40
IMPORT_PREVIEW_ROWS = 20


def format_cell(value: object) -> str:
    text = str(value)
    if len(text) > MAX_CELL_LENGTH:
        text = text[: MAX_CELL_LENGTH - 1] + "…"
    return text


def fill_treeview(tree: ttk.Treeview, df: pd.DataFrame, max_rows: int) -> None:
    tree.delete(*tree.get_children())
    cols = column_names(df)
    tree.configure(columns=cols)
    for col in cols:
        tree.heading(col, text=col)
        tree.column(col, width=110, stretch=True)
    for _, row in df.head(max_rows).iterrows():
        tree.insert("", tk.END, values=[format_cell(v) for v in row.tolist()])


class CsvPlotterApp(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("CSV Plotter")
        self.geometry("1100x700")
        self.df: pd.DataFrame | None = None
        self.current_figure: Figure | None = None
        self._canvas: FigureCanvasTkAgg | None = None
        self._toolbar: NavigationToolbar2Tk | None = None
        self.click_points: list[tuple[float, float]] = []
        self._point_artists: list = []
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

        points = ttk.LabelFrame(right, text="Punkte per Mausklick im Plot", padding=4)
        points.pack(fill=tk.X, pady=4)
        self.points_list = tk.Listbox(points, height=3)
        self.points_list.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        ttk.Button(points, text="Punkte löschen", command=self.clear_click_points).pack(
            side=tk.RIGHT, padx=4
        )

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
        dialog = ImportDialog(self, path)
        self.wait_window(dialog)
        if dialog.result is None:
            return
        df, params = dialog.result
        self.df = df
        self.file_label.config(text=path)
        self._fill_preview(df)
        self._fill_column_selectors(df)
        param_text = (
            f"skiprows={params['skiprows']}, Trennzeichen={params['sep']}, "
            f"Dezimalzeichen={params['decimal']}"
        )
        self.status.config(
            text=f"{len(df)} Zeilen, {len(df.columns)} Spalten geladen "
            f"({param_text}): {path}"
        )

    def _fill_preview(self, df: pd.DataFrame) -> None:
        fill_treeview(self.tree, df, PREVIEW_ROWS)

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
        self.current_figure = fig
        self._show_figure(fig)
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
        self._canvas.mpl_connect("button_press_event", self._on_canvas_click)
        self._toolbar = NavigationToolbar2Tk(self._canvas, self.canvas_frame)
        self._toolbar.update()
        self._redraw_click_points()

    def _on_canvas_click(self, event) -> None:
        if self.current_figure is None or event.inaxes is None or event.button != 1:
            return
        if self._toolbar is not None and getattr(self._toolbar, "mode", ""):
            return
        x, y = float(event.xdata), float(event.ydata)
        self.click_points.append((x, y))
        line, annotation = add_click_marker(event.inaxes, x, y)
        self._point_artists.extend([line, annotation])
        if self._canvas is not None:
            self._canvas.draw()
        self._refresh_points_list()
        self.status.config(text=f"Punkt gesetzt: x={x:.6g}, y={y:.6g}")

    def _redraw_click_points(self) -> None:
        self._point_artists = []
        if self.current_figure is None or not self.current_figure.axes:
            return
        ax = self.current_figure.axes[0]
        for x, y in self.click_points:
            line, annotation = add_click_marker(ax, x, y)
            self._point_artists.extend([line, annotation])
        self._refresh_points_list()

    def clear_click_points(self) -> None:
        self.click_points = []
        for artist in self._point_artists:
            try:
                artist.remove()
            except ValueError:
                pass
        self._point_artists = []
        if self._canvas is not None:
            self._canvas.draw()
        self._refresh_points_list()
        self.status.config(text="Punkte zurückgesetzt.")

    def _refresh_points_list(self) -> None:
        self.points_list.delete(0, tk.END)
        for i, (x, y) in enumerate(self.click_points, start=1):
            self.points_list.insert(tk.END, f"{i}: x={x:.6g}, y={y:.6g}")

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


class ImportDialog(tk.Toplevel):
    def __init__(self, master: tk.Tk, path: str) -> None:
        super().__init__(master)
        self.title("CSV importieren")
        self.path = path
        self.result: tuple[pd.DataFrame, dict] | None = None
        self._params = (0, "auto", "auto")
        self._sep_labels = {label: key for key, label in SEPARATOR_OPTIONS}
        self._dec_labels = {label: key for key, label in DECIMAL_OPTIONS}
        self.transient(master)
        self.grab_set()

        params = ttk.LabelFrame(self, text="Import-Parameter", padding=8)
        params.pack(fill=tk.X, padx=8, pady=8)
        ttk.Label(params, text="Zeilen überspringen (skiprows):").grid(
            row=0, column=0, sticky=tk.W
        )
        self.skiprows_var = tk.IntVar(value=0)
        ttk.Spinbox(params, from_=0, to=100000, textvariable=self.skiprows_var, width=8).grid(
            row=0, column=1, sticky=tk.W, padx=4
        )
        ttk.Label(params, text="Zeichentrennung:").grid(row=1, column=0, sticky=tk.W)
        self.sep_var = tk.StringVar(value=SEPARATOR_OPTIONS[0][1])
        sep_combo = ttk.Combobox(
            params,
            textvariable=self.sep_var,
            state="readonly",
            values=[label for _, label in SEPARATOR_OPTIONS],
            width=20,
        )
        sep_combo.grid(row=1, column=1, sticky=tk.W, padx=4)
        sep_combo.bind("<<ComboboxSelected>>", lambda _e: self.refresh_preview())
        ttk.Label(params, text="Dezimalzeichen:").grid(row=2, column=0, sticky=tk.W)
        self.dec_var = tk.StringVar(value=DECIMAL_OPTIONS[0][1])
        dec_combo = ttk.Combobox(
            params,
            textvariable=self.dec_var,
            state="readonly",
            values=[label for _, label in DECIMAL_OPTIONS],
            width=20,
        )
        dec_combo.grid(row=2, column=1, sticky=tk.W, padx=4)
        dec_combo.bind("<<ComboboxSelected>>", lambda _e: self.refresh_preview())
        ttk.Button(params, text="Vorschau aktualisieren", command=self.refresh_preview).grid(
            row=3, column=0, columnspan=2, pady=6
        )

        preview = ttk.LabelFrame(self, text=f"Vorschau – {path}", padding=8)
        preview.pack(fill=tk.BOTH, expand=True, padx=8, pady=4)
        self.tree = ttk.Treeview(preview, show="headings", height=10)
        vsb = ttk.Scrollbar(preview, orient=tk.VERTICAL, command=self.tree.yview)
        hsb = ttk.Scrollbar(preview, orient=tk.HORIZONTAL, command=self.tree.xview)
        self.tree.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)
        self.tree.grid(row=0, column=0, sticky="nsew")
        vsb.grid(row=0, column=1, sticky="ns")
        hsb.grid(row=1, column=0, sticky="ew")
        preview.rowconfigure(0, weight=1)
        preview.columnconfigure(0, weight=1)

        self.error_label = ttk.Label(self, text="", foreground="red")
        self.error_label.pack(fill=tk.X, padx=8)

        buttons = ttk.Frame(self, padding=8)
        buttons.pack(fill=tk.X)
        ttk.Button(buttons, text="Übernehmen", command=self.accept).pack(side=tk.RIGHT, padx=4)
        ttk.Button(buttons, text="Abbrechen", command=self.destroy).pack(side=tk.RIGHT)

        self.protocol("WM_DELETE_WINDOW", self.destroy)
        self.refresh_preview()

    def _current_params(self) -> tuple[int, str, str]:
        try:
            skiprows = int(self.skiprows_var.get())
        except (tk.TclError, ValueError):
            skiprows = 0
        sep_key = self._sep_labels.get(self.sep_var.get(), "auto")
        dec_key = self._dec_labels.get(self.dec_var.get(), "auto")
        return skiprows, sep_key, dec_key

    def refresh_preview(self) -> None:
        skiprows, sep_key, dec_key = self._current_params()
        try:
            df = load_csv(
                self.path,
                skiprows=skiprows,
                sep=sep_key,
                decimal=dec_key,
                nrows=IMPORT_PREVIEW_ROWS,
            )
        except Exception as exc:
            self.error_label.config(text=str(exc))
            return
        self._params = (skiprows, sep_key, dec_key)
        self.error_label.config(text="")
        fill_treeview(self.tree, df, IMPORT_PREVIEW_ROWS)

    def accept(self) -> None:
        skiprows, sep_key, dec_key = self._params
        try:
            df = load_csv(self.path, skiprows=skiprows, sep=sep_key, decimal=dec_key)
        except Exception as exc:
            self.error_label.config(text=str(exc))
            return
        self.result = (df, {"skiprows": skiprows, "sep": sep_key, "decimal": dec_key})
        self.destroy()


def main() -> None:
    app = CsvPlotterApp()
    app.mainloop()
