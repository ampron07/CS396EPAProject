# epaData — EPA Power Plant Emissions Data Explorer

**CS 396 — Western Kentucky University**
**Team:** Luke Brown and Am Pron

## Project overview

epaData is a Flask application for exploring power plant emissions data from
the U.S. Environmental Protection Agency's Clean Air Markets Program Data
(CAMPD). It stores annual and daily records, plus TRACI 2.2 characterization
factors, in a local SQLite database.

The application currently provides:

- Annual and daily emissions search, filters, sorting, pagination, charts, and
  filtered CSV downloads.
- Keyword-based search descriptions for supported states, fuels, years, and
  high-CO₂ searches. This is a limited keyword parser, not general
  natural-language search.
- TRACI 2.2 substance lookup by name or CAS number.
- An impact assessment that aggregates daily **or** annual emissions by
  facility and applies exact TRACI air-emission factors.
- A CO₂ forecast dashboard and an operational sensitivity analysis.
- Upload forms for annual/daily CSV data and TRACI `.xlsx` workbooks.

## Requirements

- Python and `pip`
- A web browser
- Internet access for the Chart.js and Plotly charts, which are loaded from
  CDNs
- CAMPD files if you want to import or replace the emissions data

Python dependencies are listed in `requirements.txt`.

## Setup and run

From the repository root, create and activate a virtual environment.

**Windows PowerShell**

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

**macOS/Linux**

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

To start the local Flask development server:

```bash
python run.py
```

Open <http://127.0.0.1:5000>. Stop the server with **Ctrl+C**. `run.py` enables
Flask debug mode; use it for local development, not as a production server.

## Data and database

The app uses `epa_data.db` in the repository root. The database is local and
ignored by Git. Tables are created when the app or import scripts initialize
the SQLAlchemy models, but importing records is a separate step.

Included data files:

- `data/CAMPD_2025.csv` — annual CAMPD extract.
- `data/traci_2_2.xlsx` — TRACI 2.2 characterization factors.

The daily CAMPD CSV is not included in Git. Download it from the
[CAMPD Custom Data Download tool](https://campd.epa.gov/data/custom-data-download)
and save it as `data/Daily Emissions 2026.csv`.

The import scripts expect these exact paths and CAMPD column names:

- Annual: `CAMPD_2025.csv` in the repository root. The included annual extract
  is under `data`; copy it into the expected location before importing:

  ```powershell
  Copy-Item .\data\CAMPD_2025.csv .\CAMPD_2025.csv
  ```

- Daily: `data/Daily Emissions 2026.csv`
- TRACI: `data/traci_2_2.xlsx`

Run the imports from the repository root:

```powershell
python scripts/import_campd.py
python scripts/import_daily_csv.py
python scripts/import_traci.py
```

**Warning:** Each importer deletes the existing records in its corresponding
table before importing. Back up `epa_data.db` first if you need to preserve
existing data. The source CSVs and workbook must have the expected format and
columns.

## Application pages

- **Annual Emissions** (`/annual`): Search annual records and download filtered
  results.
- **Daily Data** (`/daily`): Search daily records and view CO₂ totals by day,
  month, quarter, or year.
- **TRACI 2.2** (`/traci`): Search substances and inspect their
  characterization factors.
- **Impact Assessment** (`/traci/impacts`): Choose daily or annual records and
  a category—global warming, acidification, photochemical smog, or particulate
  health potential—with optional year, state, and facility filters. Emissions
  in short tons are converted to kilograms and multiplied by exact TRACI 2.2
  factors. Results include a facility chart, a detailed results table, and a
  CSV export at `/traci/impacts.csv`.
- **Predictions** (`/predictions`): Choose a facility and a 7-, 30-, or 90-day
  forecast horizon. Forecasts compare linear regression, Ridge regression,
  and a 7-day seasonal baseline, with chronological holdout metrics.
- **Upload Data** (`/upload`): Upload annual/daily CSV data or a TRACI workbook.

## Forecast and sensitivity details

The time-series forecast uses historical dates and CO₂ mass; it does not use
future operating data. A facility needs at least 45 dated, nonnegative CO₂
observations and at least 75% coverage of its date span. The most recent 20%
of observations are held out for model evaluation; dates without records are
not treated as zero. After evaluation, the forecast models are fit again on
all available observations. Longer horizons are more uncertain.

The Predictions page also offers a separate operational Ridge regression. It
uses daily facility aggregates for gross load, heat input, operating time, and
CO₂. Unit-day rows missing any required value are excluded before aggregation;
at least 45 complete facility-days are required. The dashboard compares
single-input scenarios from -30% to +30% in 5% increments while holding the
other two inputs at their median values, and provides CSV and chart-image
exports.

These are model projections and conditional model-response scenarios—not
official EPA forecasts, causal estimates, or evidence that changing an
operating input causes the predicted change. Gross load and heat input may be
correlated, and some hypothetical input combinations may not be physically
realistic.

## Tests

Run the project tests from the repository root:

```powershell
python -m unittest discover -s tests -v
```

These tests cover selected calculation behavior; they do not replace testing
with the CAMPD data you plan to use.

## Project structure

| Path | Purpose |
|---|---|
| `run.py` | Creates and runs the Flask app |
| `app/routes.py` | Annual/daily search, uploads, downloads, and predictions |
| `app/traci_impact_routes.py` | Impact assessment routes and aggregation |
| `app/predictions.py` | Date-based forecast calculations |
| `app/sensitivity.py` | Operational sensitivity model and scenarios |
| `app/traci_impacts.py` | TRACI factor matching and impact calculations |
| `app/templates/` | Jinja2 page templates |
| `app/static/` | CSS and JavaScript for page styling and charts |
| `scripts/models.py` | SQLAlchemy models and SQLite connection |
| `scripts/import_*.py` | CAMPD and TRACI import scripts |
| `scripts/traci_data.py` | TRACI workbook parsing and validation |
| `tests/` | Focused automated tests |

## Data source and acknowledgments

Emissions data: U.S. Environmental Protection Agency,
[Clean Air Markets Program Data (CAMPD)](https://campd.epa.gov/).

Developed for CS 396 at Western Kentucky University using publicly available
EPA data and open-source Python libraries.
