"""Read Qualtrics distribution history; one finished invitation is enough."""
import csv


def load_completed_emails(csv_file):
    completed = set()
    with open(csv_file, newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        print("CSV columns:", reader.fieldnames)
        if not {"Email Address", "Status"}.issubset(reader.fieldnames or []):
            raise ValueError("CSV needs 'Email Address' and 'Status' columns")
        for row in reader:
            email = (row["Email Address"] or "").strip().lower()
            status = (row["Status"] or "").strip().lower()
            if email and status == "survey finished":
                completed.add(email)
    return completed
