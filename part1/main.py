"""Run in Google Colab: !python main.py"""
from pathlib import Path
from src.completion import load_completed_emails
from src.reports import make_reports

# ===================================================
# PASTE YOUR FILE PATHS HERE
# ===================================================

ROSTER_FILE = "part1/Rosters/Omnibus F26 Rosters.xlsx"

DISTRIBUTION_FILE = "part1/Distribution/Distribution_history_2026-12-01T15-17-08-717Z.csv"

OUTPUT_FOLDER = "part1/Output Lists"

# ===================================================

def main():

    completed = load_completed_emails(DISTRIBUTION_FILE)

    make_reports(
        ROSTER_FILE,
        completed,
        OUTPUT_FOLDER
    )

    print('All rosters are updated.')


if __name__ == "__main__":
    main()