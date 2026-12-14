# Omnibus Data Workspace

The Omnibus Data Workspace is a local Streamlit application for preparing, inspecting, and visualizing Omnibus survey datasets. It provides a browser-based interface so users can work with CSV files without writing Python code for each analysis.

The intended workflow is **Clean CSVs → View CSVs → View Visualizations**. Users who already have prepared datasets can navigate directly to the relevant page.

## 1. Getting started from the terminal

### Prerequisites

- A complete copy of the project folder, including the `pages/` directory and any data and processing modules required by those pages.
- Python 3.10 or newer, as specified in `pyproject.toml`. Python 3.12 is a reasonable choice for a new installation.
- A terminal and a web browser.
- An internet connection for the initial dependency installation.
- The `uv` package manager (recommended), or Python's built-in virtual environment and pip tools.

### Step 1: Open a terminal

On macOS, open Terminal using Spotlight (`Command + Space`, then search for Terminal). On Windows, open PowerShell. On Linux, open your preferred terminal application.

### Step 2: Navigate to the project folder

If you received the project as a ZIP archive, extract it first. Navigate to the extracted project folder, not to the `pages/` subfolder.

For example, on macOS or Linux:

```bash
cd ~/Downloads/visualization-website
ls
```

On Windows PowerShell:

```powershell
cd "$HOME\Downloads\visualization-website"
Get-ChildItem
```

Replace the example path with the actual location of the project. Put paths containing spaces in quotation marks. You should see `app.py`, `Home.py`, `pyproject.toml`, `uv.lock`, and the `pages/` directory. If you do not, check your current directory using `pwd` (macOS/Linux) or `Get-Location` (PowerShell).

If you have a Git repository URL instead of a downloaded folder, you can use `git clone <repository-url>` and then `cd` into the cloned directory. Replace the placeholder with the actual URL.

### Step 3: Install uv (first-time setup only)

Check whether uv is installed:

```bash
uv --version
```

If the command is not recognized, install uv using one of the following methods.

macOS/Linux:

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

Windows PowerShell:

```powershell
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```

Alternatively, if Python and pip are already installed:

```bash
python -m pip install uv
```

Close and reopen your terminal if necessary, navigate back to the project folder, and run `uv --version` again. See the [uv installation guide](https://docs.astral.sh/uv/getting-started/installation/) for additional installation options.

### Step 4: Install the project dependencies

From the project root, run:

```bash
uv sync
```

This creates or updates the project's `.venv` virtual environment and installs dependencies using `pyproject.toml` and `uv.lock`. The first installation may take several minutes. You do not need to manually activate the environment when using `uv run`.

To explicitly select Python 3.12 if necessary:

```bash
uv python install 3.12
uv sync --python 3.12
```

### Step 5: Launch the website

```bash
uv run streamlit run app.py
```

Streamlit starts a local web server and normally opens the application in your browser. If it does not, navigate to:

**http://localhost:8501**

Use the Local URL printed in the terminal if a different port is selected. Keep the terminal running while using the website. The correct entry point is `app.py`, not `Home.py` or an individual page script.

### Step 6: Stop and restart the website

When finished, return to the terminal and press `Ctrl+C`. Closing the browser tab alone does not stop the server.

For subsequent sessions, navigate to the project folder and run:

```bash
uv run streamlit run app.py
```

Run `uv sync` again when project dependencies change.

## 2. Alternative installation using pip

If you prefer not to use uv, create a virtual environment from the project root.

macOS/Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Windows PowerShell:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
```

Windows Command Prompt:

```bat
py -m venv .venv
.venv\Scripts\activate.bat
```

Install the dependencies and launch the application:

```bash
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m pip install "streamlit>=1.46,<2" "openpyxl>=3.1.5" "matplotlib>=3.10.9"
python -m streamlit run app.py
```

The additional installation command is intentional: the supplied `requirements.txt` does not list openpyxl or matplotlib and allows older Streamlit releases than `pyproject.toml`. The navigation API used by the application requires a compatible recent Streamlit release. Using uv is preferred for consistency with the lockfile.

After stopping the server, use `deactivate` to leave the virtual environment. Activate it again before starting the application in a new terminal session.

## 3. Navigating the website

The browser title is **Omnibus Data Workspace**. The application uses a wide layout, a collapsed sidebar by default, and a navigation menu across the top of the page.

| Page | Purpose |
| --- | --- |
| Home | Starting point and links to the three main tools. |
| Clean CSVs | Import CSV files, remove unnecessary columns, and save cleaned datasets. |
| View CSVs | Browse, inspect, and download previously saved datasets. |
| View Visualizations | Explore interactive charts and analyze datasets. |

The Home page displays the heading **Welcome to Omnibus Analysis** and three navigation cards. Click a card's page link or use the top navigation menu. You can return to Home at any time.

## 4. Clean CSVs

The cleaning page prepares raw survey exports for subsequent analysis. Its stated purpose is column removal and saving cleaned datasets, rather than automatically correcting all data quality issues.

### Recommended cleaning workflow

1. Keep an untouched copy of each original CSV outside the working dataset collection.
2. Open **Clean CSVs** from Home or the top navigation.
3. Import the CSV file or files using the controls provided on the page.
4. Inspect the available columns and identify unnecessary fields, such as administrative export metadata that is not needed for analysis.
5. Select the columns to remove. Retain survey responses, identifiers, dates, and other fields required by your analysis or codebook.
6. Review the selection before saving. Check that important survey variables have not been removed accidentally.
7. Save the cleaned dataset using the page's save controls.
8. Navigate to **View CSVs** and verify that the saved dataset is available and contains the expected columns and records.

### Cleaning considerations

Survey exports from different years may contain different column names, question numbering, or metadata. Do not assume that a column position in one file corresponds to the same question in another file. Consult the relevant survey codebook before removing fields or combining years.

Removing columns is not the same as removing duplicate responses, imputing missing values, recoding categories, or harmonizing survey questions. Do not assume these transformations have been performed unless the application explicitly reports them.

## 5. View CSVs

This page is intended for inspecting and downloading previously saved datasets. Use it after cleaning a file and before interpreting visualizations.

1. Select **View CSVs** in the navigation menu.
2. Choose a previously saved dataset using the available controls.
3. Inspect the table, paying particular attention to column names, sample records, missing values, and unexpected values.
4. Confirm that the dataset corresponds to the intended survey or year.
5. Download the dataset using the provided download control if you need a copy for external analysis, archiving, or sharing.

If the complete project provides a Master CSV or aggregation option, inspect that output separately from individual cleaned files. Verify which years and variables were included before using aggregated results. The exact aggregation procedure is not established by the supplied navigation files.

A downloaded CSV can be opened in spreadsheet software or analyzed in Python or R. Keep in mind that spreadsheet software may automatically reinterpret dates, identifiers, or numeric-looking text.

## 6. View Visualizations

The visualization page is intended to support interactive exploration and analysis of datasets.

### Recommended analysis workflow

1. Confirm that the intended data has been cleaned and inspected.
2. Open **View Visualizations**.
3. Select the dataset, variables, or filters offered by the page, where applicable.
4. Review the chart title, axis labels, legend, units, and any displayed sample sizes.
5. Compare groups or survey years only when the underlying questions and response categories are comparable.
6. Where interactive chart controls are available, use them to inspect individual values or adjust the displayed range.
7. Record the dataset and filters used when reporting a result so that the analysis can be reproduced.

When interpreting percentages, check the denominator and treatment of missing responses. When interpreting trends, consider changes in survey wording, sampling, and available years. A visual association alone does not establish causation.

The project declares Plotly and Matplotlib as dependencies. Specific charts, filter names, export options, and statistical calculations depend on the visualization page implementation.

## 7. Example end-to-end workflow

Suppose you receive a new Omnibus survey export for a particular year.

- Preserve the original CSV as a backup.
- Launch the website from the terminal using `uv run streamlit run app.py`.
- Open **Clean CSVs**, import the export, remove fields that are not needed, and save the cleaned dataset.
- Open **View CSVs** and check that the expected survey responses remain available.
- Download the cleaned file if a separate copy is needed.
- Open **View Visualizations** and explore the relevant survey results using the controls available in the application.
- Document any cleaning choices and analysis filters, then stop the server with `Ctrl+C`.

## 8. Project structure

The following structure combines the supplied root files with the page paths explicitly referenced by `app.py`. The original README also identifies `processing/` and `data/` as project directories; their contents were not supplied for verification.

```text
visualization-website/
├── app.py
├── Home.py
├── pyproject.toml
├── requirements.txt
├── uv.lock
├── README.md
├── pages/
│   ├── 2_Visualizations.py
│   ├── 3_CSV_Column_Cleaning.py
│   └── 4_View_CSVs.py
├── processing/                 # Reusable processing modules, if present
├── data/                       # Local project data, if present
└── .venv/                      # Generated during environment setup
```

| File | Responsibility |
| --- | --- |
| `app.py` | Configures Streamlit, registers pages, and runs top navigation. |
| `Home.py` | Displays the welcome page and navigation cards. |
| `pages/3_CSV_Column_Cleaning.py` | Implements the CSV cleaning page. |
| `pages/4_View_CSVs.py` | Implements the dataset inspection page. |
| `pages/2_Visualizations.py` | Implements the visualization page. |
| `pyproject.toml` | Declares Python compatibility and project dependencies. |
| `uv.lock` | Records resolved dependency versions for reproducible installation. |
| `requirements.txt` | Provides an alternative, currently less complete, pip dependency list. |

## 9. Dependencies

| Package | Purpose |
| --- | --- |
| Streamlit | Browser interface, navigation, and interactive controls. |
| pandas | Tabular data manipulation and CSV processing. |
| NumPy | Numerical operations. |
| Plotly | Interactive visualization capabilities. |
| openpyxl | Excel workbook support. |
| Matplotlib | Statistical and other plotting capabilities. |

These are the dependencies declared in `pyproject.toml`; the table describes their general roles rather than asserting that every package is used by every page.

## 10. Troubleshooting

| Problem | Suggested resolution |
| --- | --- |
| `uv: command not found` | Install uv, reopen the terminal, and check `uv --version`. |
| `app.py` does not exist | Navigate to the project root and check the directory listing. |
| Missing page or invalid page path | Verify that all three referenced scripts exist under `pages/` with the exact filenames and capitalization shown above. |
| `ModuleNotFoundError` | Run `uv sync`, then launch with `uv run streamlit run app.py`. For pip, confirm the virtual environment is active and all dependencies are installed. |
| Navigation API error | Check the installed Streamlit version using `uv run streamlit --version`; prefer the locked environment. |
| Browser does not open | Manually open the Local URL printed in the terminal. |
| Port 8501 is occupied | Stop the other server or run `uv run streamlit run app.py --server.port 8502` and open `http://localhost:8502`. |
| CSV cannot be read | Verify that the file is a valid CSV, check its encoding and delimiter, and confirm that it is not corrupted. |
| Cleaned file is not visible | Confirm that the save operation completed, that the expected data directory exists, and that the application has permission to access it. |
| Visualization is empty | Check that the dataset exists, required variables are available, and any active filters leave records to display. |

If an error persists, copy the complete traceback from the terminal along with the command you ran and the page where the error occurred. Avoid including confidential survey responses in bug reports.

## 11. Data storage, privacy, and sharing

The local server runs on your computer. `localhost` is not a public website address. Closing the browser does not necessarily delete saved datasets; persistence depends on the page implementation and storage configuration. Back up important cleaned datasets and original survey files independently.

Do not commit confidential survey data, credentials, or virtual environments to a public Git repository. Before sharing or deploying the application, confirm that you have permission to distribute the data and that the hosting environment provides appropriate access controls.

For a hosted deployment, Streamlit Community Cloud is one possible option. A deployment would need the complete project, `app.py` as its entry point, compatible dependencies, and a suitable data storage strategy. Local files on a hosted service may not persist across restarts.

## 12. Documentation scope

This README reflects the supplied `app.py`, `Home.py`, `pyproject.toml`, `requirements.txt`, `uv.lock`, and original README. The three feature-page scripts and processing modules were not included in the supplied files. Consequently, the feature walkthroughs describe the confirmed page purposes and recommended user workflows rather than verified button-by-button instructions. Exact save locations, filename conventions, Master CSV generation, codebook mapping, chart types, and filter behavior should be documented after reviewing those implementations. The application was not executed as part of this documentation update.
