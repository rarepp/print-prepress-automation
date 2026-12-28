# Industrial Print Production & Pre-Press Automation Suite

A Python CLI and desktop GUI toolset built to eliminate manual pre-press bottlenecks, prevent print-run defects, and standardize multi-format print batches on production floor workstations.

<img width="862" height="1002" alt="image" src="https://github.com/user-attachments/assets/d0508acf-d227-48e2-95be-c1b147e0ccc8" />


## Production Problems Solved

In commercial digital printing environments, incoming customer PDFs frequently cause downstream press delays and material waste:

- **Mixed Page Dimensions:** Multi-page orders containing varying physical dimensions waste roll media and require manual sorting before RIP (Raster Image Processor) queuing.
- **Corrupted Romanian Diacritics:** Improperly encoded PDFs often render comma-below characters (`ș`, `Ș`, `ț`, `Ț`) as missing-glyph boxes or legacy cedilla variants (`ş`, `ţ`), forcing manual typesetting corrections.
- **Unembedded Fonts & Complex Vector Layers:** Missing font subsets or heavy transparency/vector stacks stall RIP processing or print incorrectly.
- **Poor Book Scans:** Skewed pages, yellowed paper, gutter shadows and faded text reproduce badly when reprinted.

## Installation

```bash
pip install -r requirements.txt
```

- **Ghostscript** is required for font embedding (`gs` or `gswin64c` must be on your PATH).
- **Times New Roman** font files are used for diacritic repair. The default location is `C:\Windows\Fonts`.

## Desktop App

```bash
python gui.py
```

1. Choose a PDF, or a folder for Flatten & Merge, using the browse buttons or drag and drop (needs `tkinterdnd2`).
2. Select an operation and its options.
3. Click **Run Pre-Press Job** and follow the progress in the execution log.

On Windows, drag and drop from Explorer is blocked if the app runs as administrator.

## Command Line

Run these from the project root.

### Sort & split by page size

```bash
python -m src.sort_by_dimensions order.pdf -o output_sorted

# Total area (m2), average size and per-format subtotals, no files written
python -m src.sort_by_dimensions order.pdf --stats-only
```

Area is based on each page's MediaBox, counted once, without copies, bleed margins or roll waste.

### Repair Romanian diacritics

```bash
python -m src.repair_diacritics input.pdf fixed.pdf
```

Use `--font-dir` to point to a different font folder.

### Embed & subset fonts

```bash
python -m src.embed_fonts_gs input.pdf prepress.pdf
```

### Flatten & merge a folder

```bash
python -m src.flatten_and_merge ./orders -o combined.pdf --dpi 200
```

### Clean a scanned book

```bash
# Check the settings on one page first (writes preview.png)
python -m src.clean_book scan.pdf --preview 12

# Clean the whole book (writes scan_clean.pdf)
python -m src.clean_book scan.pdf

# Pure black & white, 8 parallel processes
python -m src.clean_book scan.pdf --mode clean_bw --workers 8
```

Pages are rendered and saved at 300 DPI. The tuning constants (`NOISE_CUT`, `INK_FULL`, `MIN_LOCAL`) are at the top of `src/clean_book.py`.

## Project Structure

```text
print-prepress-automation/
├── src/
│   ├── sort_by_dimensions.py   # Page size analysis, area stats & batch splitter
│   ├── repair_diacritics.py    # Glyph-level Romanian diacritic redaction & font injection
│   ├── embed_fonts_gs.py       # Ghostscript prepress font embedding & subsetting wrapper
│   ├── flatten_and_merge.py    # High-DPI rasterization & multi-PDF consolidation
│   └── clean_book.py           # Scanned book deskew, background removal & text boost
├── gui.py                      # Desktop operator interface (drag-and-drop + live execution log)
└── requirements.txt
```
