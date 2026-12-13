\# Industrial Print Production \& Pre-Press Automation Suite



A Python CLI and desktop GUI toolset built to eliminate manual pre-press bottlenecks, prevent print-run defects, and standardize multi-format print batches on production floor workstations.

![Pre-Press Automation Desktop GUI]

<img width="797" height="707" alt="image" src="https://github.com/user-attachments/assets/56071756-c107-46e7-80ee-ffd29796e663" />


\---



\## Production Problems Solved



In commercial digital printing environments, incoming customer PDFs frequently cause downstream press delays and material waste:

\* \*\*Mixed Page Dimensions:\*\* Multi-page orders containing varying physical dimensions waste roll media and require manual sorting before RIP (Raster Image Processor) queuing.

\* \*\*Corrupted Romanian Diacritics:\*\* Improperly encoded PDFs often render comma-below characters (`ș`, `Ș`, `ț`, `Ț`) as missing-glyph boxes or legacy cedilla variants (`ş`, `ţ`), forcing manual typesetting corrections.

\* \*\*Unembedded Fonts \& Complex Vector Layers:\*\* Missing font subsets or heavy transparency/vector stacks stall RIP processing or print incorrectly.



\---



\## Architecture \& Modules



```text

print-prepress-automation/

├── src/

│   ├── sort\_by\_dimensions.py   # Geometry parser \& roll-width batch splitter

│   ├── repair\_diacritics.py    # Glyph-level Romanian diacritic redaction \& font injection

│   ├── embed\_fonts\_gs.py       # Ghostscript prepress font embedding \& subsetting wrapper

│   └── flatten\_and\_merge.py    # High-DPI rasterization \& multi-PDF consolidation

├── gui.py                      # Desktop operator interface (drag-and-drop + live execution log)

├── Launch\_PrePress.bat         # One-click Windows launcher (auto-provisions virtual environment)

└── requirements.txt

