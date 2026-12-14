
"""View cleaned survey CSVs and build the master dataset."""

from pathlib import Path

import pandas as pd
import streamlit as st

from processing.preprocessing import load_codebook
from processing.master_adapter import load_manifest, build_master_from_cleaned


# ======================================
# FILE PATHS
# ======================================

BASE_DIR = Path(__file__).resolve().parents[1]

DATA_DIR = BASE_DIR / "data"

CSV_DIR = DATA_DIR / "cleaned_csvs"

MANIFEST_PATH = DATA_DIR / "dataset_manifest.json"

MASTER_CSV = DATA_DIR / "master.csv"

AUDIT_CSV = DATA_DIR / "preprocessing_audit.csv"

CODEBOOK_CSV = DATA_DIR / "master_codebook.csv"

CODEBOOK_XLSX = DATA_DIR / "master_codebook.xlsx"

DATA_DIR.mkdir(
    parents=True,
    exist_ok=True
)

CSV_DIR.mkdir(
    parents=True,
    exist_ok=True
)


# ======================================
# HELPER FUNCTIONS
# ======================================

@st.cache_data(show_spinner=False)
def load_csv(path, modified_time, encoding="utf-8-sig", delimiter=","):

    return pd.read_csv(
        path,
        dtype=str,
        encoding=encoding,
        sep=delimiter,
        keep_default_na=False,
        skip_blank_lines=False
    )


def get_codebook_path():

    if CODEBOOK_XLSX.exists():

        return CODEBOOK_XLSX

    if CODEBOOK_CSV.exists():

        return CODEBOOK_CSV

    return None




# ======================================
# PAGE HEADER
# ======================================

st.title("View CSVs")

st.write(
    "View individual cleaned datasets or combine "
    "them into the standardized master dataset."
)

st.divider()


# ======================================
# VIEW MODE
# ======================================

view_mode = st.radio(
    "Select dataset type",
    [
        "Individual CSVs",
        "Master CSV"
    ],
    horizontal=True
)

csv_files = sorted(
    CSV_DIR.glob("omnibus_*.csv")
)

manifest = load_manifest(
    MANIFEST_PATH
)


# ======================================
# INDIVIDUAL CSV MODE
# ======================================

if view_mode == "Individual CSVs":

    if not csv_files:

        st.info(
            "No cleaned CSV files found."
        )

        st.page_link(
            "pages/3_CSV_Column_Cleaning.py",
            label="Import and Clean CSVs"
        )

        st.stop()

    selected_file = st.selectbox(

        "Select a dataset",

        csv_files,

        format_func=lambda path: path.name
    )

    info = manifest.get(
        selected_file.name,
        {}
    )

    if info:

        st.caption(
            "Original filename: "
            + info.get(
                "original_filename",
                "Unknown"
            )
        )


# ======================================
# MASTER CSV MODE
# ======================================

else:

    st.header("Master Dataset")

    st.write(
        "Combine the saved cleaned CSV files using "
        "the master question codebook."
    )

    codebook_path = get_codebook_path()

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Cleaned datasets",
        len(csv_files)
    )

    col2.metric(
        "Master codebook",
        "Available"
        if codebook_path
        else "Missing"
    )

    col3.metric(
        "Master CSV",
        "Available"
        if MASTER_CSV.exists()
        else "Not built"
    )


    # ==================================
    # AVAILABLE CLEANED DATASETS
    # ==================================

    st.subheader("Available Cleaned Datasets")

    if csv_files:

        datasets = []

        for path in csv_files:

            info = manifest.get(
                path.name,
                {}
            )

            datasets.append({

                "Cleaned filename": path.name,

                "Original filename": info.get(
                    "original_filename",
                    "Unknown"
                ),

                "Year": info.get(
                    "year",
                    ""
                ),

                "Manifest available": (
                    "Yes" if info else "No"
                )
            })

        st.dataframe(
            pd.DataFrame(datasets),
            hide_index=True,
            use_container_width=True
        )

    else:

        st.warning(
            "No cleaned CSV files are available."
        )

        st.page_link(
            "pages/3_CSV_Column_Cleaning.py",
            label="Import and Clean CSVs"
        )


    # ======================================
    # EXISTING MASTER CODEBOOK
    # ======================================

    st.subheader("Master Codebook")

    codebook_path = get_codebook_path()

    if codebook_path is not None:

        try:

            codebook = load_codebook(codebook_path)

            st.success(
                f"Using existing codebook: {codebook_path.name}"
            )

            with st.expander("View Master Codebook"):

                st.dataframe(
                    codebook,
                    use_container_width=True,
                    hide_index=True
                )

                st.caption(
                    f"{len(codebook):,} question mappings"
                )

        except Exception as exc:

            st.error(f"Invalid master codebook: {exc}")
            st.stop()

    else:

        st.error(
            "Master codebook not found. "
            "Place master_codebook.csv or "
            "master_codebook.xlsx in the data folder."
        )

        st.stop()


    # ==================================
    # MASTER DATASET BUILD SETTINGS
    # ==================================

    st.subheader("Build Master CSV")

    require_all = st.checkbox(
        "Require all surverys to be present. Uncheck this if not using all available surveys",
        value=False,
        help="Missing surveys in the codebook are always skipped. This option only checks uploaded files."
    )

    positions = "original"

    st.caption(
        "The master CSV is rebuilt from the saved cleaned "
        "datasets each time. Rebuilding does not append "
        "duplicate rows to the previous master CSV."
    )


    # ==================================
    # RUN PREPROCESSING
    # ==================================

    if st.button(

        "Build / Update Master CSV",

        type="primary",

        disabled=(
            codebook_path is None
            or not csv_files
        )
    ):

        try:

            with st.spinner(
                "Standardizing and combining cleaned CSVs..."
            ):

                master_data, audit = build_master_from_cleaned(

                    codebook_path=codebook_path,

                    cleaned_dir=CSV_DIR,

                    manifest_path=MANIFEST_PATH,

                    positions=positions,

                    require_all=require_all
                )

                master_temp = MASTER_CSV.with_suffix(
                    ".tmp"
                )

                audit_temp = AUDIT_CSV.with_suffix(
                    ".tmp"
                )

                master_data.to_csv(
                    master_temp,
                    index=False
                )

                audit.to_csv(
                    audit_temp,
                    index=False
                )

                audit_temp.replace(
                    AUDIT_CSV
                )

                master_temp.replace(
                    MASTER_CSV
                )

            load_csv.clear()

            st.success(

                f"Master CSV created with "
                f"{len(master_data):,} responses "

                f"from "
                f"{master_data['survey'].nunique()} "
                f"surveys."
            )

            skipped = audit[
                audit["issue"] == "Dataset not uploaded yet; skipped"
            ]

            if not skipped.empty:

                st.warning(
                    f"{skipped['filename'].nunique()} surveys listed "
                    "in the codebook have not been uploaded yet."
                )

                with st.expander("View missing datasets"):

                    st.dataframe(
                        skipped[["filename"]].drop_duplicates(),
                        hide_index=True
                    )

        except Exception as exc:

            st.error(
                f"Preprocessing failed: {exc}"
            )

            if MASTER_CSV.exists():

                st.warning(
                    "The previous master CSV is still "
                    "available below."
                )


    # ==================================
    # SELECT MASTER CSV
    # ==================================

    if not MASTER_CSV.exists():

        st.info(
            "Build the master CSV to begin viewing "
            "the combined dataset."
        )

        st.stop()

    selected_file = MASTER_CSV

    st.caption(
        "Showing the most recently saved master CSV. "
        "Rebuild it after changing datasets or the codebook."
    )


# ======================================
# LOAD SELECTED DATASET
# ======================================

try:

    df = load_csv(
        selected_file,
        selected_file.stat().st_mtime_ns,
        manifest.get(selected_file.name, {}).get("encoding", "utf-8-sig"),
        manifest.get(selected_file.name, {}).get("delimiter", ",")
    )

except Exception as exc:

    st.error(
        f"Could not load dataset: {exc}"
    )

    st.stop()


# ======================================
# DATASET STATISTICS
# ======================================

st.divider()

st.header(selected_file.name)

col1, col2, col3 = st.columns(3)

col1.metric(
    "Rows",
    f"{len(df):,}"
)

col2.metric(
    "Columns",
    len(df.columns)
)

col3.metric(
    "Cleaned datasets",
    len(csv_files)
)


# ======================================
# MASTER DATASET FILTERS
# ======================================

if view_mode == "Master CSV":

    st.subheader("Filter Dataset")

    col1, col2, col3 = st.columns(3)

    with col1:

        if "year" in df.columns:

            years = sorted(
                df["year"].unique()
            )

            selected_years = st.multiselect(
                "Year",
                years,
                default=years
            )

            df = df[
                df["year"].isin(
                    selected_years
                )
            ]

    with col2:

        if "semester" in df.columns:

            semesters = sorted(
                df["semester"].unique()
            )

            selected_semesters = st.multiselect(
                "Semester",
                semesters,
                default=semesters
            )

            df = df[
                df["semester"].isin(
                    selected_semesters
                )
            ]

    with col3:

        if "survey" in df.columns:

            sources = sorted(
                df["survey"].unique()
            )

            selected_sources = st.multiselect(
                "Source dataset",
                sources,
                default=sources
            )

            df = df[
                df["survey"].isin(
                    selected_sources
                )
            ]


# ======================================
# COLUMN SELECTION
# ======================================

st.subheader("Columns to display")

selected_columns = st.multiselect(

    "Select columns",

    options=list(df.columns),

    default=list(df.columns),

    key=f"columns_{selected_file.name}"
)


# ======================================
# DISPLAY DATA
# ======================================

st.caption(
    f"Displaying {len(df):,} rows "
    f"and {len(selected_columns)} columns."
)

if selected_columns:

    st.dataframe(
        df[selected_columns],
        use_container_width=True,
        hide_index=True
    )

else:

    st.info(
        "Select at least one column to display."
    )


# ======================================
# DOWNLOAD DATA
# ======================================

col1, col2 = st.columns(2)

with col1:

    st.download_button(

        "Download Full CSV",

        data=selected_file.read_bytes(),

        file_name=selected_file.name,

        mime="text/csv"
    )

with col2:

    if selected_columns:

        st.download_button(

            "Download Filtered CSV",

            data=df[selected_columns].to_csv(
                index=False
            ).encode("utf-8-sig"),

            file_name=f"filtered_{selected_file.name}",

            mime="text/csv"
        )


# ======================================
# PREPROCESSING AUDIT
# ======================================

if (
    view_mode == "Master CSV"
    and AUDIT_CSV.exists()
):

    st.divider()

    with st.expander(
        "View Preprocessing Audit"
    ):

        audit = pd.read_csv(
            AUDIT_CSV
        )

        st.dataframe(
            audit,
            use_container_width=True,
            hide_index=True
        )

        st.download_button(

            "Download Preprocessing Audit",

            data=AUDIT_CSV.read_bytes(),

            file_name="preprocessing_audit.csv",

            mime="text/csv"
        )
