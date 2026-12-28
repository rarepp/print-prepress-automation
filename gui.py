import os
import sys
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, scrolledtext, ttk

# Optional native drag-and-drop support (falls back gracefully to click-to-browse)
try:
    from tkinterdnd2 import DND_FILES, TkinterDnD
    HAS_DND = True
except ImportError:
    HAS_DND = False

from src.clean_book import clean_pdf
from src.embed_fonts_gs import embed_fonts
from src.flatten_and_merge import flatten_and_merge
from src.repair_diacritics import fix_romanian_pdf_fonts
from src.sort_by_dimensions import analyze_and_split


class TextRedirector:
    """Redirects print() output from backend modules straight into the GUI log window."""
    def __init__(self, widget: scrolledtext.ScrolledText):
        self.widget = widget

    def write(self, text: str) -> None:
        self.widget.after(0, self._append, text)

    def _append(self, text: str) -> None:
        self.widget.configure(state="normal")
        self.widget.insert(tk.END, text)
        self.widget.see(tk.END)
        self.widget.configure(state="disabled")

    def flush(self) -> None:
        pass


class PrePressGUI:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("Print Pre-Press Automation Suite")
        height = min(800, self.root.winfo_screenheight() - 80)
        self.root.geometry(f"700x{height}")
        self.root.minsize(700, 560)
        self.root.configure(padx=20, pady=16)

        self.selected_path = tk.StringVar(value="")
        self.selected_tool = tk.StringVar(value="sort")
        self.stats_only = tk.BooleanVar(value=False)
        self.dpi_var = tk.IntVar(value=200)
        self.bw_mode = tk.BooleanVar(value=False)

        self._build_ui()

    def _build_ui(self) -> None:
        # Header
        tk.Label(
            self.root,
            text="Industrial Print Pre-Press Automation",
            font=("Segoe UI", 14, "bold"),
        ).pack(anchor="w")
        tk.Label(
            self.root,
            text="Select or drop a PDF (or folder for batch merge), choose an operation, and run.",
            font=("Segoe UI", 9),
            fg="#555555",
        ).pack(anchor="w", pady=(0, 12))

        # Drop / Input Zone
        drop_frame = tk.LabelFrame(self.root, text=" 1. Input Target ", font=("Segoe UI", 9, "bold"), padx=12, pady=10)
        drop_frame.pack(fill="x", pady=(0, 12))

        drop_hint = (
            "Drag & Drop PDF or Folder here — or use the buttons below"
            if HAS_DND
            else "Select a PDF file (or folder for Batch Flatten & Merge)"
        )
        self.drop_label = tk.Label(
            drop_frame,
            text=drop_hint,
            bg="#f0f4f8",
            fg="#1f2937",
            relief="groove",
            height=3,
            font=("Segoe UI", 9),
        )
        self.drop_label.pack(fill="x", pady=(0, 8))

        if HAS_DND:
            # Accept drops anywhere in the window, not only on the grey box
            self.root.drop_target_register(DND_FILES)
            self.root.dnd_bind("<<Drop>>", self._on_drop)

        btn_row = tk.Frame(drop_frame)
        btn_row.pack(fill="x")
        ttk.Button(btn_row, text="Browse PDF File...", command=self._browse_file).pack(side="left", padx=(0, 8))
        ttk.Button(btn_row, text="Browse Folder...", command=self._browse_folder).pack(side="left")

        self.path_display = tk.Label(
            drop_frame,
            textvariable=self.selected_path,
            fg="#0f5132",
            font=("Consolas", 9),
            anchor="w",
        )
        self.path_display.pack(fill="x", pady=(6, 0))

        # Operation Selector
        op_frame = tk.LabelFrame(self.root, text=" 2. Select Pre-Press Operation ", font=("Segoe UI", 9, "bold"), padx=12, pady=10)
        op_frame.pack(fill="x", pady=(0, 12))

        operations = [
            ("sort", "Sort & Split by Page Dimensions (mm) — partitions mixed-size batches into roll files"),
            ("diacritics", "Repair Romanian Diacritics (ș, Ș, ț, Ț) — glyph redaction & font injection"),
            ("embed", "Embed & Subset Fonts (Ghostscript) — rebuilds press-ready PDF compliance"),
            ("flatten", "Rasterize & Merge Folder to Flattened PDF — prevents RIP layer errors"),
            ("clean", "Clean Scanned Book — deskews, whitens paper & boosts faded text"),
        ]

        for val, label in operations:
            ttk.Radiobutton(
                op_frame,
                text=label,
                variable=self.selected_tool,
                value=val,
                command=self._update_options,
            ).pack(anchor="w", pady=2)

        # Dynamic Options Bar
        self.opts_frame = tk.Frame(op_frame)
        self.opts_frame.pack(fill="x", pady=(8, 0))

        self.stats_check = ttk.Checkbutton(
            self.opts_frame,
            text="Stats only (total area & average dimensions, no files written)",
            variable=self.stats_only,
        )
        self.dpi_label = tk.Label(self.opts_frame, text="Raster DPI:")
        self.dpi_spin = ttk.Spinbox(self.opts_frame, from_=72, to=600, increment=50, textvariable=self.dpi_var, width=6)
        self.bw_check = ttk.Checkbutton(
            self.opts_frame,
            text="Pure black & white (default is grayscale)",
            variable=self.bw_mode,
        )

        self._update_options()

        # Run Button
        self.run_btn = ttk.Button(self.root, text="Run Pre-Press Job", command=self._start_job)
        self.run_btn.pack(fill="x", pady=(0, 10))

        # Console Output Log
        log_frame = tk.LabelFrame(self.root, text=" Execution Log ", font=("Segoe UI", 9, "bold"), padx=8, pady=6)
        log_frame.pack(fill="both", expand=True)

        self.log_box = scrolledtext.ScrolledText(
            log_frame,
            height=12,
            font=("Consolas", 9),
            state="disabled",
            bg="#111827",
            fg="#e5e7eb",
        )
        self.log_box.pack(fill="both", expand=True)

        sys.stdout = TextRedirector(self.log_box)
        sys.stderr = TextRedirector(self.log_box)

    def _update_options(self) -> None:
        for widget in self.opts_frame.winfo_children():
            widget.pack_forget()

        tool = self.selected_tool.get()
        if tool == "sort":
            self.stats_check.pack(anchor="w")
        elif tool == "flatten":
            self.dpi_label.pack(side="left", padx=(0, 6))
            self.dpi_spin.pack(side="left")
        elif tool == "clean":
            self.bw_check.pack(anchor="w")

    def _on_drop(self, event) -> None:
        # splitlist handles paths with spaces and multi-file drops
        paths = self.root.tk.splitlist(event.data)
        if not paths:
            return
        path = paths[0]
        if not os.path.isdir(path) and not path.lower().endswith(".pdf"):
            print(f"ERROR: Not a PDF file or folder: {path}")
            return
        if len(paths) > 1:
            print(f"Multiple items dropped, using only: {os.path.basename(path)}")
        self.selected_path.set(path)
        if os.path.isdir(path):
            self.selected_tool.set("flatten")
            self._update_options()

    def _browse_file(self) -> None:
        path = filedialog.askopenfilename(filetypes=[("PDF Files", "*.pdf")])
        if path:
            self.selected_path.set(path)

    def _browse_folder(self) -> None:
        path = filedialog.askdirectory()
        if path:
            self.selected_path.set(path)
            self.selected_tool.set("flatten")
            self._update_options()

    def _start_job(self) -> None:
        target = self.selected_path.get().strip()
        if not target or not os.path.exists(target):
            messagebox.showwarning("Missing Input", "Please select or drop a valid PDF file or folder first.")
            return

        self.run_btn.configure(state="disabled")
        print(f"\n--- Starting job on: {os.path.basename(target)} ---")
        thread = threading.Thread(target=self._execute_task, args=(target,), daemon=True)
        thread.start()

    def _execute_task(self, target: str) -> None:
        tool = self.selected_tool.get()
        try:
            if tool == "sort":
                if os.path.isdir(target):
                    raise ValueError("Dimension sorting requires a single PDF file, not a folder.")
                out_dir = os.path.join(os.path.dirname(target), "output_sorted")
                analyze_and_split(target, out_dir, self.stats_only.get())

            elif tool == "diacritics":
                if os.path.isdir(target):
                    raise ValueError("Diacritic repair requires a single PDF file.")
                base, ext = os.path.splitext(target)
                out_pdf = f"{base}_diacritics_fixed{ext}"
                fix_romanian_pdf_fonts(target, out_pdf)

            elif tool == "embed":
                if os.path.isdir(target):
                    raise ValueError("Font embedding requires a single PDF file.")
                base, ext = os.path.splitext(target)
                out_pdf = f"{base}_prepress{ext}"
                embed_fonts(target, out_pdf)

            elif tool == "flatten":
                if not os.path.isdir(target):
                    raise ValueError("Flatten & Merge requires a folder containing PDF files.")
                out_pdf = os.path.join(target, "combined_flattened.pdf")
                flatten_and_merge(target, out_pdf, self.dpi_var.get())

            elif tool == "clean":
                if os.path.isdir(target):
                    raise ValueError("Book cleaning requires a single PDF file.")
                base, ext = os.path.splitext(target)
                out_pdf = f"{base}_clean{ext}"
                mode = "clean_bw" if self.bw_mode.get() else "clean_gray"
                clean_pdf(target, out_pdf, mode=mode)

            print("--- Job completed successfully ---")
        except Exception as exc:
            print(f"ERROR: {exc}")
        finally:
            self.root.after(0, lambda: self.run_btn.configure(state="normal"))


def main() -> None:
    root = TkinterDnD.Tk() if HAS_DND else tk.Tk()
    PrePressGUI(root)
    root.mainloop()


if __name__ == "__main__":
    main()
