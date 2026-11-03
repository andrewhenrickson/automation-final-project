"""Run in Google Colab: !python main.py"""
from pathlib import Path
from completion import load_completed_emails
from reports import make_reports

# ===================================================
# PASTE YOUR FILE PATHS HERE
# ===================================================

ROSTER_FILE = "/content/Omnibus F26 Rosters.xlsx"

DISTRIBUTION_FILE = "/content/Distribution_history_2026-11-03T16-39-51-650Z.csv"

OUTPUT_FOLDER = "/content/professor_reports"

# ===================================================

def main():

    completed = load_completed_emails(DISTRIBUTION_FILE)

    make_reports(
        ROSTER_FILE,
        completed,
        OUTPUT_FOLDER
    )


if __name__ == "__main__":
    main()