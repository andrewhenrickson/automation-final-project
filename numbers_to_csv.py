
import subprocess
from pathlib import Path

# Folder containing your .numbers files
INPUT_DIR = Path("/Users/andrewhenrickson/desktop/repo/automation-final-project/cleaned_csvs")

# Folder where CSV files will be saved
OUTPUT_DIR = Path("/Users/andrewhenrickson/desktop/repo/automation-final-project/cleaned_csvs_fixed")

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

APPLESCRIPT = """
on run argv
    set inputFile to item 1 of argv
    set outputFile to item 2 of argv

    set inputAlias to POSIX file inputFile as alias

    tell application "Numbers"
        activate

        -- Open the file without relying on the return value
        open inputAlias

        -- Wait for Numbers to load the document
        set docRef to missing value

        repeat 30 times
            delay 1

            try
                set docRef to first document whose file is inputAlias
                exit repeat
            end try
        end repeat

        -- Verify that the document opened
        if docRef is missing value then
            error "Could not find opened document: " & inputFile
        end if

        -- Export to CSV
        export docRef to POSIX file outputFile as CSV

        -- Close without saving changes
        close docRef saving no
    end tell
end run
"""

numbers_files = sorted(INPUT_DIR.glob("*.numbers"))

print("Found {} Numbers files".format(len(numbers_files)))

success = 0
failed = 0

for i, file in enumerate(numbers_files, 1):
    output_file = OUTPUT_DIR / (file.stem + ".csv")

    try:
        result = subprocess.run(
            [
                "osascript",
                "-e",
                APPLESCRIPT,
                str(file.resolve()),
                str(output_file.resolve())
            ],
            capture_output=True,
            text=True,
            timeout=120
        )

        if result.returncode != 0:
            raise RuntimeError(result.stderr.strip())

        if output_file.exists():
            success += 1
            print("[{}/{}] Converted: {}".format(
                i, len(numbers_files), file.name
            ))
        else:
            failed += 1
            print("No CSV created:", file.name)

    except Exception as e:
        failed += 1
        print("Failed:", file.name)
        print("Error:", e)

print("\nConversion complete!")
print("Successful:", success)
print("Failed:", failed)
