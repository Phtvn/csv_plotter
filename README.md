# CSV Plotter

Desktop-Anwendung mit grafischer Oberfläche (Tkinter), um Datensätze aus
`.csv`-Dateien zu laden und direkt als Diagramme anzuzeigen und als PNG zu
exportieren.

## Funktionen

- CSV-Datei per Dateidialog öffnen; danach Import-Dialog mit Datenvorschau und
  einstellbaren Parametern: `skiprows` (Zeilen überspringen), Zeichentrennung
  und Dezimalzeichen (jeweils inkl. automatischer Erkennung)
- Automatische Erkennung von Trennzeichen und Kodierung (UTF-8, Latin-1,
  Semikolon mit Dezimalkomma, Komma, Tabulator)
- Tabellenvorschau der geladenen Daten
- Punkte per Linksklick im Plot setzen: x-/y-Werte werden als Annotation im
  Diagramm und in einer Liste angezeigt (inkl. „Punkte löschen“)
- Auswahl von X-/Y-Spalte und Plot-Typ: Linienplot, Streudiagramm,
  Balkendiagramm, Histogramm
- Optionaler Diagrammtitel
- Plot wird in der App angezeigt (inkl. Zoom-/Speicher-Toolbar) und kann als
  PNG gespeichert werden

## Voraussetzungen

- Python 3.10 oder neuer
- Unter Linux zusätzlich das Tk-Systempaket, z. B. `sudo apt install python3-tk`
  (unter Windows und macOS ist Tk bereits enthalten)

## Installation

### Variante A: direkt aus dem GitHub-Repository installieren

Voraussetzung: Git ist installiert (z. B. Git for Windows). **Wichtig:** die URL
muss mit `git+` beginnen, sonst versucht pip, die HTML-Seite als Archiv zu
entpacken:

```powershell
pip install "git+https://github.com/Phtvn/csv_plotter.git"
```

### Variante B: Repository klonen und lokal installieren

```bash
git clone https://github.com/Phtvn/csv_plotter.git
cd csv_plotter
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

## Starten

Nach Variante A steht ein Konsolenbefehl zur Verfügung:

```bash
csv-plotter
# oder:
python -m csv_plotter
```

Nach Variante B (aus dem Projektverzeichnis):

```bash
python main.py
```

Zum Ausprobieren liegt eine Beispieldatei unter `examples/temperaturen.csv`.

## Bedienung

1. Auf **„CSV-Datei öffnen …"** klicken und eine `.csv`-Datei wählen.
2. Im Import-Dialog die Vorschau prüfen und ggf. `skiprows`, Zeichentrennung und
   Dezimalzeichen anpassen (Button **„Vorschau aktualisieren"**), dann
   **„Übernehmen"** klicken.
3. In der Datenvorschau prüfen, ob die Spalten korrekt erkannt wurden.
4. X-Achse, Y-Achse und Plot-Typ auswählen, optional einen Titel eingeben.
5. Auf **„Plot erstellen"** klicken.
6. Per Linksklick im Plot Punkte setzen — die x-/y-Werte erscheinen als
   Annotation im Diagramm und in der Liste darunter.
7. Optional: **„Plot als PNG speichern …"** klicken.

Hinweis: Beim Histogramm wird nur die X-Achse als Wertequelle verwendet.

## Projektstruktur

```
main.py                  Einstiegspunkt (startet die GUI)
csv_plotter/
  data.py                CSV laden, Spalten erkennen, Plot-Daten aufbereiten
  plotting.py            Matplotlib-Figures erzeugen (ohne GUI-Dependency)
  gui.py                 Tkinter-Oberfläche
tests/
  test_core.py           Unit-Tests für Laden und Plotten
examples/
  temperaturen.csv       Beispieldatei
```

## Tests

```bash
python -m unittest discover -s tests -v
```
