import os
import tempfile
import unittest

import pandas as pd

from csv_plotter.data import column_names, load_csv, numeric_columns, prepare_xy
from csv_plotter.plotting import PLOT_TYPES, create_figure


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
