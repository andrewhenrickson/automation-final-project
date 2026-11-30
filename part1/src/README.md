# Omnibus survey completion reports (Google Colab)

This minimal project creates one workbook per professor with a completion status for every roster entry. A student's survey counts as complete if **any** of their Qualtrics invitations is `Survey Finished`, even if they received multiple invitations or appear on multiple rosters.

## Colab setup
1. Upload `omnibus_simple.zip` to Google Colab's Files pane.
2. Run:
   ```python
   !unzip -o omnibus_simple.zip -d /content/omnibus_simple
   %cd /content/omnibus_simple
   !pip -q install -r requirements.txt
   ```
3. Upload **one** roster `.xlsx` and **one** Qualtrics distribution-history `.csv` to `/content/omnibus_simple/` using the Files pane.
4. Run:
   ```python
   !python main.py
   ```
5. Colab downloads `Professor_Completion_Reports.zip` with one spreadsheet for each professor.

## Status rules
- `Complete`: email matches at least one `Survey Finished` invitation.
- `Not Completed`: email is present, but no finished invitation was found.
- `Needs Review`: roster email is missing or invalid.

The report uses distribution history, not raw survey answers. Confirm this captures every completed survey before using the statuses for course credit. Review students marked `Not Completed` who may have completed through an anonymous survey link or using a different email address.
