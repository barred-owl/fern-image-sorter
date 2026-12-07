"""
Image Sorter — classify images into Typed / Handwritten folders.
Dependencies: Pillow  →  pip install Pillow
"""

import json
import os
import random
import shutil
import tkinter as tk
from pathlib import Path
from tkinter import messagebox

from PIL import Image, ImageTk

# ── Constants ──────────────────────────────────────────────────────────────
# Folder to sort — must sit in the same directory as this script.
TARGET_FOLDER_NAME = "fern_images_dataset"
SCRIPT_DIR = Path(__file__).resolve().parent

PROGRESS_FILE = "sorter_progress.json"
SUPPORTED_EXT = {".jpg", ".jpeg", ".png", ".gif", ".bmp", ".tiff", ".webp"}

CATEGORY_TYPED       = "Typed"
CATEGORY_HANDWRITTEN = "Handwritten"
CATEGORY_DOUBLE      = "Double"

KEY_TYPED       = "1"
KEY_HANDWRITTEN = "2"
KEY_DOUBLE      = "3"
KEY_UNDO        = "u"
KEY_SAVE_EXIT   = "q"


# ── Main Application ───────────────────────────────────────────────────────
class ImageSorter:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("Image Sorter")
        self.root.configure(bg="#1a1a1a")

        # State
        self.source_dir: Path | None = None
        self.images:     list[Path]  = []
        self.index:      int         = 0          # current position
        self.history:    list[dict]  = []          # for undo
        self.photo_ref               = None        # keep Tk reference alive

        self._build_ui()
        self._pick_folder()

    # ── UI ─────────────────────────────────────────────────────────────────
    def _build_ui(self):
        # Top label — file name + progress
        self.info_var = tk.StringVar(value="")
        info_lbl = tk.Label(
            self.root, textvariable=self.info_var,
            bg="#1a1a1a", fg="#cccccc",
            font=("Courier New", 13), pady=6,
        )
        info_lbl.pack(side=tk.TOP, fill=tk.X)

        # Image canvas — fills remaining space
        self.canvas = tk.Canvas(self.root, bg="#111111", highlightthickness=0)
        self.canvas.pack(fill=tk.BOTH, expand=True)

        # Button bar
        btn_frame = tk.Frame(self.root, bg="#1a1a1a", pady=10)
        btn_frame.pack(side=tk.BOTTOM, fill=tk.X)

        btn_cfg = dict(font=("Courier New", 13, "bold"), relief=tk.FLAT,
                       cursor="hand2", padx=18, pady=10, bd=0)

        self.btn_typed = tk.Button(
            btn_frame, text="[1]  Typed",
            bg="#2563eb", fg="white", activebackground="#1d4ed8",
            command=self._sort_typed, **btn_cfg,
        )
        self.btn_typed.pack(side=tk.LEFT, expand=True, fill=tk.X, padx=(16, 6))

        self.btn_hand = tk.Button(
            btn_frame, text="[2]  Handwritten",
            bg="#16a34a", fg="white", activebackground="#15803d",
            command=self._sort_handwritten, **btn_cfg,
        )
        self.btn_hand.pack(side=tk.LEFT, expand=True, fill=tk.X, padx=(6, 6))

        self.btn_double = tk.Button(
            btn_frame, text="[3]  Double",
            bg="#7c3aed", fg="white", activebackground="#6d28d9",
            command=self._sort_double, **btn_cfg,
        )
        self.btn_double.pack(side=tk.LEFT, expand=True, fill=tk.X, padx=(6, 6))

        self.btn_undo = tk.Button(
            btn_frame, text="[U]  Undo",
            bg="#b45309", fg="white", activebackground="#92400e",
            command=self._undo, **btn_cfg,
        )
        self.btn_undo.pack(side=tk.LEFT, expand=True, fill=tk.X, padx=(6, 6))

        self.btn_exit = tk.Button(
            btn_frame, text="[Q]  Save & Exit",
            bg="#6b7280", fg="white", activebackground="#4b5563",
            command=self._save_and_exit, **btn_cfg,
        )
        self.btn_exit.pack(side=tk.LEFT, expand=True, fill=tk.X, padx=(6, 16))

        # Force focus back to root whenever canvas or buttons are clicked
        self.canvas.bind("<Button-1>", lambda _: self.root.focus_set())
        for widget in (self.btn_typed, self.btn_hand, self.btn_double, self.btn_undo, self.btn_exit):
            widget.bind("<Button-1>", lambda _: self.root.focus_set(), add="+")

        # Keyboard shortcuts — bound on root so they always fire
        self.root.bind(KEY_TYPED,             lambda _: self._sort_typed())
        self.root.bind(KEY_TYPED.upper(),     lambda _: self._sort_typed())
        self.root.bind(KEY_HANDWRITTEN,       lambda _: self._sort_handwritten())
        self.root.bind(KEY_HANDWRITTEN.upper(), lambda _: self._sort_handwritten())
        self.root.bind(KEY_DOUBLE,            lambda _: self._sort_double())
        self.root.bind(KEY_DOUBLE.upper(),      lambda _: self._sort_double())
        self.root.bind(KEY_UNDO,              lambda _: self._undo())
        self.root.bind(KEY_UNDO.upper(),      lambda _: self._undo())
        self.root.bind(KEY_SAVE_EXIT,         lambda _: self._save_and_exit())
        self.root.bind(KEY_SAVE_EXIT.upper(), lambda _: self._save_and_exit())
        self.root.bind("<Configure>",         lambda _: self._redraw())

    # ── Folder & progress ──────────────────────────────────────────────────
    def _pick_folder(self):
        folder = SCRIPT_DIR / TARGET_FOLDER_NAME
        if not folder.is_dir():
            messagebox.showerror(
                "Folder not found",
                f"Couldn't find '{TARGET_FOLDER_NAME}' next to this script.\n\n"
                f"Expected it at:\n{folder}",
            )
            self.root.destroy()
            return

        self.source_dir = folder
        self._ensure_category_dirs()
        self._load_images()   # scans folder — already excludes anything sorted so far
        self._load_progress() # loads undo history only; index always starts at 0
        self.index = 0

        if not self.images:
            if self.history:
                messagebox.showinfo(
                    "All done!",
                    "No unsorted images remain in the folder.\n"
                    "(Press Undo after reopening if you need to pull one back.)",
                )
            else:
                messagebox.showinfo("No images", "No supported images found in that folder.")
            self.root.destroy()
            return

        # Give the root window keyboard focus as soon as the dialog closes
        self.root.focus_force()
        self._show_image()

    def _ensure_category_dirs(self):
        for name in (CATEGORY_TYPED, CATEGORY_HANDWRITTEN, CATEGORY_DOUBLE):
            (self.source_dir / name).mkdir(exist_ok=True)

    def _load_images(self):
        images = [
            p for p in self.source_dir.iterdir()
            if p.is_file() and p.suffix.lower() in SUPPORTED_EXT
        ]
        random.shuffle(images)
        self.images = images

    def _progress_path(self) -> Path:
        return self.source_dir / PROGRESS_FILE

    def _save_progress(self):
        data = {"history": self.history}
        with open(self._progress_path(), "w") as f:
            json.dump(data, f, indent=2)

    def _load_progress(self):
        p = self._progress_path()
        if not p.exists():
            self.history = []
            return
        try:
            with open(p) as f:
                data = json.load(f)
            self.history = data.get("history", [])
        except Exception:
            self.history = []

    # ── Image display ──────────────────────────────────────────────────────
    def _show_image(self):
        if self.index >= len(self.images):
            leftover = self._find_leftover_images()
            if leftover:
                # Something is still sitting in the folder that our in-memory
                # list doesn't know about (added later, unusual extension
                # that got fixed, stale progress file, etc). Pick it up
                # instead of falsely declaring the sort finished.
                random.shuffle(leftover)
                self.images.extend(leftover)
            else:
                self._all_done()
                return

        path = self.images[self.index]
        total = len(self.images)
        self.info_var.set(
            f"  {path.name}    [{self.index + 1} / {total}]   "
            f"({total - self.index - 1} remaining)"
        )
        self._current_path = path
        self._redraw()

    def _find_leftover_images(self) -> list[Path]:
        """Re-scan the source folder for supported images not already
        tracked in self.images (covers stale progress files, files added
        after the run started, etc)."""
        known = set(self.images)
        return [
            p for p in self.source_dir.iterdir()
            if p.is_file() and p.suffix.lower() in SUPPORTED_EXT and p not in known
        ]

    def _redraw(self):
        if not hasattr(self, "_current_path"):
            return
        try:
            img = Image.open(self._current_path)
        except Exception:
            self.canvas.delete("all")
            self.canvas.create_text(
                self.canvas.winfo_width() // 2,
                self.canvas.winfo_height() // 2,
                text="⚠  Could not load image",
                fill="#ef4444", font=("Courier New", 16),
            )
            return

        cw = self.canvas.winfo_width()  or self.root.winfo_screenwidth()
        ch = self.canvas.winfo_height() or (self.root.winfo_screenheight() - 120)
        if cw < 10 or ch < 10:
            return

        iw, ih = img.size
        scale  = min(cw / iw, ch / ih)
        nw, nh = max(1, int(iw * scale)), max(1, int(ih * scale))
        img    = img.resize((nw, nh), Image.LANCZOS)

        self.photo_ref = ImageTk.PhotoImage(img)
        self.canvas.delete("all")
        self.canvas.create_image(cw // 2, ch // 2, anchor=tk.CENTER,
                                  image=self.photo_ref)

    # ── Sorting actions ────────────────────────────────────────────────────
    def _move(self, category: str):
        if self.index >= len(self.images):
            return
        src  = self.images[self.index]
        dest = self.source_dir / category / src.name

        if dest.exists():
            stem, suffix = src.stem, src.suffix
            counter = 1
            while dest.exists():
                dest = self.source_dir / category / f"{stem}_{counter}{suffix}"
                counter += 1

        shutil.move(str(src), str(dest))
        self.history.append({
            "from": str(dest),
            "to":   str(src),
        })
        self.index += 1
        self._save_progress()
        self.root.focus_force()   # reclaim focus after any internal widget interaction
        self._show_image()

    def _sort_typed(self):
        self._move(CATEGORY_TYPED)

    def _sort_handwritten(self):
        self._move(CATEGORY_HANDWRITTEN)

    def _sort_double(self):
        self._move(CATEGORY_DOUBLE)

    def _undo(self):
        if not self.history:
            messagebox.showinfo("Undo", "Nothing to undo.")
            self.root.focus_force()
            return

        last = self.history.pop()
        src, dst = Path(last["from"]), Path(last["to"])
        try:
            shutil.move(str(src), str(dst))
        except Exception as e:
            messagebox.showerror("Undo failed", str(e))
            self.history.append(last)
            self.root.focus_force()
            return

        # If this image was already known to us (same-session undo), it's
        # still sitting untouched in self.images — just point back at it.
        # If it isn't (the app was restarted since it was sorted, so the
        # fresh folder scan never saw it), put it back into the queue at
        # the current position so it comes up next.
        try:
            self.index = self.images.index(dst)
        except ValueError:
            self.images.insert(self.index, dst)

        self._save_progress()
        self.root.focus_force()
        self._show_image()

    # ── Finish ─────────────────────────────────────────────────────────────
    def _all_done(self):
        pp = self._progress_path()
        if pp.exists():
            pp.unlink()
        messagebox.showinfo(
            "All done! 🎉",
            f"Every image has been sorted.\n\n"
            f"  Typed        →  {self.source_dir / CATEGORY_TYPED}\n"
            f"  Handwritten  →  {self.source_dir / CATEGORY_HANDWRITTEN}\n"
            f"  Double       →  {self.source_dir / CATEGORY_DOUBLE}",
        )
        self.root.destroy()

    def _save_and_exit(self):
        self._save_progress()
        remaining = len(self.images) - self.index
        messagebox.showinfo(
            "Progress saved",
            f"Progress saved!\n\n"
            f"  Sorted so far  : {self.index}\n"
            f"  Remaining      : {remaining}\n\n"
            "Re-open the script and choose the same folder to continue.",
        )
        self.root.destroy()


# ── Entry point ────────────────────────────────────────────────────────────
def main():
    root = tk.Tk()
    root.attributes("-fullscreen", True)
    root.bind("<Escape>", lambda _: root.attributes("-fullscreen", False))

    sw, sh = root.winfo_screenwidth(), root.winfo_screenheight()
    root.geometry(f"{sw}x{sh}+0+0")

    ImageSorter(root)
    root.mainloop()


if __name__ == "__main__":
    main()
