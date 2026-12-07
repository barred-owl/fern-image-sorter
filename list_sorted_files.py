"""
Scans the Typed / Handwritten / Double folders (created by sorter.py) and
writes a list of every file name in each into a new Excel file, one sheet
per category plus a summary.

By default it looks for those 3 folders inside 'fern_images_dataset', in the
same directory as this script. Requires: pandas, openpyxl
    pip install pandas openpyxl
"""

import pandas as pd
from pathlib import Path

# ---------------- CONFIG - edit these if needed ----------------
SCRIPT_DIR = Path(__file__).resolve().parent
OUTPUT_PATH = SCRIPT_DIR / "sorted_file_list.xlsx"
CATEGORIES = ["Typed", "Handwritten", "Double"]
# -----------------------------------------------------------------


def has_all_categories(folder: Path) -> bool:
    return folder.is_dir() and all((folder / c).is_dir() for c in CATEGORIES)


def find_source_dir() -> Path | None:
    """Look in the obvious places first, then fall back to searching the
    whole script-directory tree for a folder that directly contains all
    three category subfolders."""
    candidates = [
        SCRIPT_DIR,                             # script sits alongside Typed/Handwritten/Double
        SCRIPT_DIR / "fern_images_dataset",      # script sits next to the dataset folder
    ]
    for c in candidates:
        if has_all_categories(c):
            return c

    # Last resort: search recursively for any "Typed" folder and check
    # whether its siblings Handwritten/Double exist next to it too.
    for typed_dir in SCRIPT_DIR.rglob("Typed"):
        if typed_dir.is_dir() and has_all_categories(typed_dir.parent):
            return typed_dir.parent

    return None


def list_files(folder: Path) -> list[str]:
    if not folder.is_dir():
        return []
    return sorted(p.name for p in folder.iterdir() if p.is_file())


def main():
    all_rows = []
    summary_rows = []

    source_dir = find_source_dir()

    if source_dir is None:
        print(
            "ERROR: couldn't find a folder containing Typed/, Handwritten/, "
            "and Double/ subfolders anywhere under:\n"
            f"  {SCRIPT_DIR}\n\n"
            "Open this script and set SOURCE_DIR manually to the folder that "
            "directly contains those three subfolders."
        )
        # Still write an Excel file so the problem is visible even if the
        # console output isn't (e.g. running by double-click).
        error_df = pd.DataFrame({
            "Problem": [
                f"Could not find Typed/Handwritten/Double under {SCRIPT_DIR}. "
                "Edit SOURCE_DIR at the top of the script to point at the "
                "correct folder."
            ]
        })
        with pd.ExcelWriter(OUTPUT_PATH, engine="openpyxl") as writer:
            error_df.to_excel(writer, sheet_name="ERROR", index=False)
        print(f"\nWrote error details to: {OUTPUT_PATH}")
        return

    print(f"Using folder: {source_dir}")

    with pd.ExcelWriter(OUTPUT_PATH, engine="openpyxl") as writer:
        for category in CATEGORIES:
            folder = source_dir / category
            names = list_files(folder)

            df = pd.DataFrame({"File Name": names})
            df.to_excel(writer, sheet_name=category, index=False)

            summary_rows.append({
                "Category": category,
                "Folder Path": str(folder),
                "Folder Exists": folder.is_dir(),
                "File Count": len(names),
            })

            for name in names:
                all_rows.append({"Category": category, "File Name": name})

        summary_df = pd.DataFrame(summary_rows)
        summary_df.to_excel(writer, sheet_name="Summary", index=False)

        all_df = pd.DataFrame(all_rows, columns=["Category", "File Name"])
        all_df.to_excel(writer, sheet_name="All Files", index=False)

    total = len(all_rows)
    print(f"\nDone. Report saved to: {OUTPUT_PATH}")
    for row in summary_rows:
        print(f"  {row['Category']:<12} {row['File Count']} file(s)")
    print(f"  Total: {total} file(s)")


if __name__ == "__main__":
    main()
