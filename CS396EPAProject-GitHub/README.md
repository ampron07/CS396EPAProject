# CS396EPAProject# epaData — EPA Power Plant Emissions Data Management System

**CS 396 — Phase 1**  
**Team:** Luke Brown and Am Pron  
**Western Kentucky University**

## Project Overview

epaData is a web application that helps users search and manage power plant emissions data from the U.S. Environmental Protection Agency (EPA). Instead of opening and searching through large CSV files manually, users can import the data into a SQLite database and explore it through a web interface.

The application supports annual and daily emissions records, filtering, sorting, description-based searching, CSV uploads, and CSV downloads.

## Tools Used

- **Python** — main programming language
- **Flask** — web application and routes
- **SQLite** — stores emissions records
- **SQLAlchemy** — database models and queries
- **pandas** — reads and imports CSV data
- **HTML, CSS, and Jinja2** — web pages and result displays

## Requirements

- Python 3 with `pip` installed
- An internet connection to download the EPA data and install Python packages
- A web browser
- EPA CAMPD CSV files if you want to load the datasets used during development

## Setup Instructions

### 1. Download and open the project

Download or clone the repository, then open a terminal in the folder containing `run.py`.

### 2. Create a virtual environment (recommended)

On Windows (PowerShell):

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

On macOS or Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Install the required libraries

```bash
python -m pip install Flask SQLAlchemy pandas requests python-dotenv
```

**Note:** The `requirements.txt` in the current project ZIP is encoded as UTF-16. To install directly with `python -m pip install -r requirements.txt`, first save that file as UTF-8, or use the command above.

### 4. Get the EPA emissions datasets

The project's datasets come from the EPA **Clean Air Markets Program Data (CAMPD)** Custom Data Download tool:

https://campd.epa.gov/data/custom-data-download

Download annual unit-level emissions data for **2025** and daily unit-level emissions data for **2026** in CSV format, using the appropriate columns expected by the import scripts. Place both files in the same folder as `run.py` and rename them exactly:

- `CAMPD_2025.csv` — annual data
- `Daily Emissions 2026.csv` — daily data

These large CSV files are **not included** in the project ZIP. The source and column names must match what the import scripts expect; different export selections may require adjustments.

The TRACI 2.2 workbook is included as `data/traci_2_2.xlsx` and contains substance characterization factors.

### 5. Import the data

From the project folder, run:

```bash
python scripts/import_campd.py
python scripts/import_daily_csv.py
python scripts/import_traci.py
```

The import scripts create the SQLite database (`epa_data.db`) and the `annual_records`, `daily_records`, and `traci_records` tables as needed. The scripts print import progress or record counts. **Warning:** Rerunning an import replaces the existing records in its respective table.

### 6. Start the application

```bash
python run.py
```

Open this address in your browser:

http://127.0.0.1:5000

To stop the local server, press **Ctrl+C** in the terminal.

## How to Use the Application

**Annual Data:** Search annual emissions by facility name, state, year, fuel type, and minimum CO2 emissions. Sort results or download the filtered records as a CSV.

**Daily Data:** Search daily emissions using the available filters, including date-related options. View and compare records or grouped totals. The page also graphs filtered CO₂ totals over time using the selected daily, monthly, quarterly, or yearly view.

**TRACI 2.2 Data:** Search substances by name or CAS number, then use the impact-factor selector to chart the ten substances with the highest reported values for a factor. The chart compares TRACI characterization factors per kilogram of substance; it does not represent actual emissions, exposure, or total environmental impacts.

**Description Search:** Type a short search description using recognized keywords, such as `coal Kentucky 2025 high CO2`. The application uses those keywords to fill in search conditions. This is keyword-based, not unrestricted natural-language understanding.

**Upload:** Open the Upload page, select annual or daily emissions for a CSV, or TRACI 2.2 for an `.xlsx` workbook. The application checks the file format and required fields. Use caution with any option that replaces existing data.

**Pagination and Downloads:** Move between result pages and export filtered records using the download controls.

## Reproducing Sample Results

1. Import the EPA CSV files and run the application.
2. Open the Annual Data page.
3. Choose **Kentucky** as the state and **Coal** as the fuel type, if those options are present in the imported dataset.
4. Run the search and check that the displayed records match the filters.
5. Sort the results by CO2 emissions, then download the filtered CSV.
6. Open the downloaded file and compare its records with the search filters.
7. On the Daily Data page, try a year, month, or quarter filter and review the results.
8. Test uploading a small, correctly formatted CSV. For an invalid-file test, remove a required column and confirm that the application displays an error.

The exact record counts depend on the downloaded EPA datasets. No specific output counts are guaranteed by this README.

## Project Files

| File or folder | Purpose |
|---|---|
| `run.py` | Starts the Flask application |
| `app/routes.py` | Handles pages, searches, uploads, and downloads |
| `app/templates/` | HTML templates for the user interface |
| `app/static/style.css` | Styles the pages |
| `scripts/models.py` | Defines the database tables and connection |
| `scripts/import_campd.py` | Imports annual emissions CSV data |
| `scripts/import_daily_csv.py` | Imports daily emissions CSV data |
| `scripts/import_traci.py` | Imports TRACI 2.2 workbook data |
| `scripts/traci_data.py` | Reads and validates TRACI 2.2 workbook records |
| `app/templates/traci.html` | Searches and displays TRACI substance factors |
| `scripts/view_database.py` | Helps inspect stored records |
| `scripts/test_api.py` | Separate script used to test the EPA API |
| `phase1-ERD.html` | Proposed database design diagram |

## Data Source

U.S. Environmental Protection Agency (EPA), **Clean Air Markets Program Data (CAMPD)**: https://campd.epa.gov/

## Acknowledgments

Developed for CS 396 at Western Kentucky University. The project uses publicly available EPA emissions data and open-source Python libraries.

## CO₂ prediction dashboard (new)

Open **Predictions** in the navigation bar or visit `/predictions`. Choose a facility and a
7-, 30-, or 90-day forecast horizon. The feature requires imported daily CAMPD
records, with at least 45 distinct dated, nonnegative CO₂ observations for the
chosen facility and at least 75% coverage of its calendar span. More historical
records improve confidence; several years are recommended for seasonal behavior.

The model uses scikit-learn linear regression with calendar time and day-of-week
indicators. It holds out the most recent 20% of dates to report MAE and RMSE,
plus a constant historical-mean baseline MAE. After evaluation, it refits on all
available dates for future projections. Dates without records are **not** treated
as zero-emission days. Chart.js is loaded from a CDN; internet access is needed
for the graphs. The page remains informative if the database is empty.

The generation slider applies an explicitly hypothetical *constant emissions
intensity* scaling to each forecast; it is **not** a causal, learned generation
coefficient. Results are illustrative estimates, not official EPA forecasts.

Install updated dependencies with `python -m pip install -r requirements.txt`.
The requirements file has been converted from UTF-16 to UTF-8 for standard pip.

## Phase 2 operational sensitivity analysis

The Predictions page now includes a **separate operational Ridge regression** for
one-variable-at-a-time (OAT) scenario analysis. The original date-based Linear
Regression, Ridge Regression and seasonal-baseline forecasts remain unchanged.

For the selected facility, the operational model aggregates complete unit-day
records into daily gross load (MWh), heat input (mmBtu), operating time (sum of
unit operating hours), and CO₂ mass (short tons). Rows with missing required
values are excluded before aggregation. A complete facility-day has at least
one complete unit record; individual unit-days with missing values are excluded
and totals for those dates may therefore be incomplete. The model requires
45 usable facility-days, fits a StandardScaler + Ridge(alpha=10) pipeline,
and tests on the newest 20% of days chronologically (MAE/RMSE).

After validation, the model is refit on all available complete observations.
Its default baseline is the median observed value of each of the three inputs.
A user selects one input and a change from -30% to +30% in 5% increments;
all other inputs stay fixed. The dashboard reports baseline and scenario CO₂,
absolute and percentage changes, a sensitivity curve with a baseline reference,
scenario comparison bars, out-of-observed-range warnings, and CSV/PNG exports.
The CSV exports the model name, selected feature, input/unit, prediction,
scenario changes, MAE, and chronological train/test periods.

**Interpretation:** This is a conditional *model-response* visualization, not
causal impact estimation or a future operational forecast. Gross load and heat
input can be correlated, and hypothetical input combinations may be physically
infeasible even when each input falls within the observed individual ranges.
The data and fitted-model input ranges are facility-specific. If the complete
operational data are insufficient, the page displays an explanatory message.

### Synthetic model checks

From the project root:

```powershell
py -m unittest discover -s tests -v
```

These tests do not substitute for a live test using your imported CAMPD CSV.

## CAMPD × TRACI 2.2 impact assessment

Open **Impact Assessment** in the navigation (route `/traci/impacts`). Select
**daily OR annual** CAMPD records, a TRACI impact category, and optional year,
state, and facility filters. The application aggregates pollutant masses at the
facility level (no double counting across daily and annual source tables),
converts short tons to kg using **907.18474 kg/short ton**, and multiplies by
verified TRACI 2.2 air-emission characterization factors. The output separates
impact categories and their units, displays a top-facility chart with PNG
export, and offers a detailed CSV of pollutant masses, factors, contributions,
excluded inputs, and impact/MWh when gross load is positive.

Import data as needed:

```powershell
py scripts/import_daily_csv.py
py scripts/import_campd.py
py scripts/import_traci.py
py run.py
```

**WARNING:** Those importers may replace existing rows in their tables; back up
`epa_data.db` first. The CSVs are deliberately excluded from Git. The included
TRACI workbook contains an exact `NITROGEN OXIDES` row with CAS marker `x`,
which is used as the explicit NOx mapping. The other exact mappings are
CARBON DIOXIDE (124389) and SULFUR DIOXIDE (7446095). A missing factor is
*excluded*, never approximated with a similar substance. Blank emissions are
*unknown*, not zero. Totals with partial pollutant coverage should be treated
as partial potential-impact indicators, not comprehensive environmental or
human-health outcomes. Emissions × TRACI factors do not measure exposure,
illness, or causality. Different impact categories must never be added.

The chart uses Plotly.js from a CDN, so online access is required for the chart
unless Plotly is bundled locally. The HTML table and CSV export work offline.
