# Fern Image Sorter

Two small Python tools for sorting herbarium label images by label type and reporting the results.

| Script | Purpose |
|--------|---------|
| `sorter.py` | Full-screen app for classifying images into **Typed**, **Handwritten**, or **Double** folders using keyboard shortcuts |
| `list_sorted_files.py` | Scans the three folders and writes an Excel report of every file in each |

---

### How it works

1. On launch, the app looks for a folder named `fern_images_dataset` **next to the script**.
2. It creates `Typed/`, `Handwritten/` and `Double/` subfolders inside it.
3. Unsorted images in the folder are shuffled into a random order and shown one by one.
4. Each keypress **moves** the file into the chosen category folder (it is not copied).
5. When no images are left, a completion message appears.

### Controls

| Key | Action |
|-----|--------|
| `1` | Typed |
| `2` | Handwritten |
| `3` | Double (both typed and handwritten text) |
| `U` | Undo the last move |
| `Q` | Save progress and exit |
| `Esc` | Leave full-screen mode |

Each action also has an on-screen button. Keys work in upper or lower case.

## list_sorted_files.py

Scans the Typed, Handwritten and Double folders and writes `sorted_file_list.xlsx`.

### Output sheets

| Sheet | Contents |
|-------|----------|
| `Typed` | File names in the Typed folder |
| `Handwritten` | File names in the Handwritten folder |
| `Double` | File names in the Double folder |
| `Summary` | Category, folder path, whether the folder exists, and file count |
| `All Files` | Every file with its category, in one list |