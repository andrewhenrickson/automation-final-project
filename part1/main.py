"""Run in Google Colab: !python main.py"""
from pathlib import Path
from src.completion import load_completed_emails
from src.reports import make_reports

# ===================================================
# PASTE YOUR FILE PATHS HERE
# ===================================================

ROSTER_FILE = "/Users/marisamacdonald/Desktop/repos/automation-final-project/Datasets/Rosters/Omnibus F26 Rosters.xlsx"

DISTRIBUTION_FILE = "/Users/marisamacdonald/Desktop/repos/automation-final-project/Distribution/Distribution_history_2026-11-16T14-38-58-288Z.csv"

OUTPUT_FOLDER = "/Users/marisamacdonald/Desktop/repos/automation-final-project/Output Lists"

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