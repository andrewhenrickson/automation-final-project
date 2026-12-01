import pandas as pd
from pathlib import Path


def make_reports(roster_file, completed_emails, output_dir):

    # Create output folder
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    # Read all worksheets from the roster workbook
    rosters = pd.read_excel(roster_file, sheet_name=None)

    # Process each class
    for class_name, roster in rosters.items():

        # Find email column
        email_col = next(
            col for col in roster.columns
            if "email" in str(col).lower()
        )

        # Standardize emails
        emails = (
            roster[email_col]
            .astype("string")
            .str.strip()
            .str.lower()
        )

        # Assign completion statuses
        roster["Completion Status"] = emails.apply(
            lambda email:
                "Needs Review"
                if pd.isna(email) or "@" not in email
                else (
                    "Complete"
                    if email in completed_emails
                    else "Not Completed"
                )
        )

        # Save one Excel file for each class
        output_file = output_dir / f"{class_name}_Completion.xlsx"

        roster.to_excel(output_file, index=False)

        print(f"Created: {output_file}")

    return output_dir