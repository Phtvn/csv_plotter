import os
import tempfile
import unittest

import pandas as pd

from matplotlib.figure import Figure

from csv_plotter.data import column_names, load_csv, numeric_columns, prepare_xy
from csv_plotter.plotting import PLOT_TYPES, add_click_marker, create_figure


def write_tmp(tmp: str, name: str, content: str, encoding: str = "utf-8") -> str:
    path = os.path.join(tmp, name)
    with open(path, "w", encoding=encoding) as f:
        f.write(content)
    return path


class LoadCsvTest(unittest.TestCase):
    def test_semicolon_decimal_comma_utf8(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = write_tmp(
                tmp,
                "daten.csv",
                "Name;Wert;Temperatur\nAlpha;1,5;20,5\nBeta;2,5;21,0\n",
            )
            df = load_csv(path)
        self.assertEqual(column_names(df), ["Name", "Wert", "Temperatur"])
        self.assertEqual(len(df), 2)
        self.assertAlmostEqual(df.loc[0, "Wert"], 1.5)

    def test_comma_separated(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = write_tmp(tmp, "simple.csv", "a,b\n1,2\n3,4\n")
            df = load_csv(path)
        self.assertEqual(df.shape, (2, 2))
        self.assertEqual(column_names(df), ["a", "b"])

    def test_latin1_encoding(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = write_tmp(tmp, "latin.csv", "Stadt;Temperatur\nMünchen;18,5\n", encoding="latin-1")
            df = load_csv(path)
        self.assertEqual(df.loc[0, "Stadt"], "München")

    def test_invalid_file_raises(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "leer.csv")
            open(path, "w").close()
            with self.assertRaises(ValueError):
                load_csv(path)

    def test_numeric_columns(self):
        df = pd.DataFrame({"a": [1, 2], "b": ["x", "y"], "c": [1.5, 2.5]})
        self.assertEqual(numeric_columns(df), ["a", "c"])

    def test_prepare_xy_drops_nan_and_sorts(self):
        df = pd.DataFrame({"x": [3.0, 1.0, 2.0, None], "y": [30.0, 10.0, 20.0, 5.0]})
        data = prepare_xy(df, "x", "y", sort_by_x=True)
        self.assertEqual(list(data["x"]), [1.0, 2.0, 3.0])
        self.assertEqual(list(data["y"]), [10.0, 20.0, 30.0])

    def test_prepare_xy_single_column(self):
        df = pd.DataFrame({"x": [1.0, None, 3.0]})
        data = prepare_xy(df, "x", None)
        self.assertEqual(list(data["x"]), [1.0, 3.0])

    def test_explicit_sep_decimal_skiprows(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = write_tmp(
                tmp, "skip.csv", "# Kommentar\n# noch einer\nName;Wert\nAlpha;1,5\nBeta;2,5\n"
            )
            df = load_csv(path, skiprows=2, sep=";", decimal=",")
        self.assertEqual(column_names(df), ["Name", "Wert"])
        self.assertAlmostEqual(df.loc[0, "Wert"], 1.5)

    def test_explicit_comma_sep(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = write_tmp(tmp, "c.csv", "a,b\n1,2\n3,4\n")
            df = load_csv(path, sep=",", decimal=".")
        self.assertEqual(df.shape, (2, 2))
        self.assertEqual(df.loc[0, "a"], 1)

    def test_tab_separator_key(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = write_tmp(tmp, "t.csv", "a\tb\n1\t2,5\n")
            df = load_csv(path, sep="tab", decimal=",")
        self.assertEqual(column_names(df), ["a", "b"])
        self.assertAlmostEqual(df.loc[0, "b"], 2.5)

    def test_nrows_preview(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = write_tmp(tmp, "n.csv", "a;b\n1;2\n3;4\n5;6\n")
            df = load_csv(path, sep=";", decimal=",", nrows=2)
        self.assertEqual(len(df), 2)
        self.assertEqual(list(df["a"]), [1, 3])

    def test_wrong_explicit_sep_finds_single_column_or_raises(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = write_tmp(tmp, "w.csv", "a,b\n1,2\n")
            df = load_csv(path, sep=";", decimal=",")
        self.assertEqual(df.shape, (1, 1))


class ClickMarkerTest(unittest.TestCase):
    def test_add_click_marker_adds_line_and_annotation_with_coords(self):
        fig = Figure()
        ax = fig.add_subplot(111)
        line, annotation = add_click_marker(ax, 1.5, 2.5)
        self.assertEqual(len(ax.lines), 1)
        self.assertIs(ax.lines[0], line)
        self.assertEqual(len(ax.texts), 1)
        self.assertIn("1.5", annotation.get_text())
        self.assertIn("2.5", annotation.get_text())
        line.remove()
        annotation.remove()
        self.assertEqual(len(ax.lines), 0)
        self.assertEqual(len(ax.texts), 0)


class PlottingTest(unittest.TestCase):
    def setUp(self):
        self.df = pd.DataFrame({"x": list(range(10)), "y": [(i * i) % 7 for i in range(10)]})

    def test_each_plot_type_creates_figure_and_saves_png(self):
        for plot_type, label in PLOT_TYPES.items():
            with self.subTest(plot_type=plot_type):
                use_y = plot_type != "histogramm"
                data = prepare_xy(self.df, "x", "y" if use_y else None)
                fig = create_figure(
                    data, "x", "y" if use_y else None, plot_type=plot_type, title=label
                )
                with tempfile.TemporaryDirectory() as tmp:
                    out = os.path.join(tmp, "plot.png")
                    fig.savefig(out)
                    self.assertGreater(os.path.getsize(out), 0)

    def test_unknown_plot_type_raises(self):
        data = prepare_xy(self.df, "x", "y")
        with self.assertRaises(ValueError):
            create_figure(data, "x", "y", plot_type="kein_typ")

    def test_histogram_without_numeric_values_raises(self):
        df = pd.DataFrame({"x": ["a", "b", "c"]})
        data = prepare_xy(df, "x", None)
        with self.assertRaises(ValueError):
            create_figure(data, "x", None, plot_type="histogramm")

    def test_missing_y_raises(self):
        data = prepare_xy(self.df, "x", "y")
        with self.assertRaises(ValueError):
            create_figure(data, "x", None, plot_type="linie")


if __name__ == "__main__":
    unittest.main()
