# What this does

This program compares a **Qualtrics Distribution History CSV** with an **Excel workbook containing class rosters**, then creates **one Excel completion report per professor**. You can send each professor only their own report.

The rosters, an excel workbook with a different sheet for each class, needs a column for First name, Last name, and email.

A student is marked **Complete** if **any** invitation associated with their email address says Survey Finished. Students who receive multiple emails should only take the survey one time.

You do **not** need to know Python. Follow these steps in order.

# What you need

> 1\. The **project ZIP** containing main.py, completion.py, reports.py, and requirements.txt.
>
> 2\. The **Excel roster workbook** (.xlsx).
>
> 3\. The **Qualtrics Distribution History** export (.csv). This must be the \*distribution history\*, **not** the Survey Responses export. Its column headers must include Email Address and Status.

# Step 1 — Open Google Colab

> 1\. Visit https://colab.research.google.com/ .
>
> 2\. Click **New notebook**.
>
> 3\. You'll see a blank code cell. You can paste the commands below into cells and click the **play** (▶) button beside each cell.

# Step 2 — Upload the project ZIP and the two data files

> 1\. Click the **folder icon** on the left side of Colab to open **Files**.
>
> 2\. Click the **Upload** button (up-arrow icon).
>
> 3\. Upload all three files: the project ZIP, the Excel roster workbook, and the Qualtrics CSV.
>
> 4\. The files should appear under /content/ in the Files panel. Colab uploads are temporary; upload again if your runtime resets.

**Important:** The code below expects the project ZIP to be named omnibus_tracker.zip. If yours has a different name, replace that name in the command.

# Step 3 — Unzip the code

Paste this into a code cell and click the arrow:

*!unzip -o "/content/omnibus_tracker_with_beginner_README.zip" -d*

This creates an omnibus_tracker folder with the Python files inside.

# Step 4 — Install the required software

In a **new** code cell, paste and run:

*!pip -q install -r "/content/omnibus_tracker/requirements.txt"*

Wait until the cell finishes (the spinning indicator stops). It is normal to see installation messages.

# Step 5 — Enter your file paths (no Python knowledge required)

> 1\. In Colab's left **Files** panel, expand omnibus_tracker.
>
> 2\. Double-click **\`main.py\`** to open it in Colab's file editor.
>
> 3\. Near the top, find the section marked **PASTE YOUR FILE PATHS HERE**.
>
> 4\. Replace the examples with your own actual file names. Keep the quote marks.
>
> 5\. Save your changes (**Ctrl+S** on Windows or **Cmd+S** on Mac).

For example, if you uploaded the files directly to /content/, that section might look like:

*ROSTER_FILE = "/content/Omnibus F26 Rosters.xlsx"*

*DISTRIBUTION_FILE = "/content/Distribution_history_2026-11-03T16-39-51-650Z.csv"*

*OUTPUT_FOLDER = "/content/professor_reports"*

**How to find an exact path:** In Colab's Files panel, click the three dots beside a file and select **Copy path**. Paste that value between the quotes. File names are case-sensitive, and spaces matter.

**Only change these three lines.** You do not need to change the main() function: it uses the paths automatically.

# Step 6 — Run the tracker

In a new code cell, paste and run:

*!python "/content/omnibus_tracker/main.py"*

You should see messages indicating that a report was saved for each professor. The program will also attempt to download Professor_Completion_Reports.zip automatically.

If your browser blocks the automatic download, use the next step instead.

# Step 7 — Find and send the finished reports

> 1\. In Colab's Files panel, open /content/.
>
> 2\. Look for **\`Professor_Completion_Reports.zip\`**.
>
> 3\. Click the three dots beside the ZIP and select **Download**.
>
> 4\. On your computer, double-click the ZIP to extract the Excel files.
>
> 5\. Open and spot-check each professor's file **before** sending it. Send each professor only their own report, not the combined ZIP.

You'll see files such as:

*Settle_Completion.xlsx*

*Maliniak_Completion.xlsx*

*Harish_Completion.xlsx*

*Manna_307_Completion.xlsx*

*Manna_391_Completion.xlsx*

*Kaplow_Completion.xlsx*

*Doherty_Completion.xlsx*

*Israel-Trummel_Completion.xlsx*

Each spreadsheet includes a **Completion Status** column:

| **Status**        | **Meaning**                                                                      |
|-------------------|----------------------------------------------------------------------------------|
| **Complete**      | At least one invitation for this email has Survey Finished                       |
| **Not Completed** | No finished invitation found for that email in the supplied distribution history |
| **Needs Review**  | The roster email is missing or does not resemble an email address                |

**Important:** Not Completed means \*not found as finished in this particular export\*. If students completed through a different distribution or anonymous link, check those records before assigning course credit.

# What to do next time

You do **not** need to rewrite the code for each updated distribution history export, provided the roster format remains the same.

> 1\. Open Colab again and upload the project ZIP, current roster workbook, and new Qualtrics distribution CSV.
>
> 2\. Repeat Steps 3 and 4.
>
> 3\. Update the two input paths in main.py if the filenames changed.
>
> 4\. Run Step 6, download the new reports, and review them.
