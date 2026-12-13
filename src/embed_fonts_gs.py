import argparse
import os
import shutil
import subprocess
import sys


def find_ghostscript() -> str:
    for executable in ("gs", "gswin64c", "gswin32c"):
        path = shutil.which(executable)
        if path:
            return path
    raise EnvironmentError(
        "Ghostscript executable not found in PATH. Install Ghostscript and ensure 'gs' or 'gswin64c' is accessible."
    )


def embed_fonts(input_pdf: str, output_pdf: str) -> None:
    if not os.path.exists(input_pdf):
        raise FileNotFoundError(f"Input PDF not found: {input_pdf}")

    gs_bin = find_ghostscript()
    gs_command = [
        gs_bin,
        "-dNOPAUSE",
        "-dBATCH",
        "-dPDFSETTINGS=/prepress",
        "-dEmbedAllFonts=true",
        "-dSubsetFonts=true",
        "-sDEVICE=pdfwrite",
        f"-sOutputFile={output_pdf}",
        input_pdf,
    ]

    try:
        print(f"Embedding fonts via {os.path.basename(gs_bin)}...")
        subprocess.run(gs_command, check=True)
        print(f"Done! Pre-press PDF saved as: {output_pdf}")
    except subprocess.CalledProcessError as exc:
        print(f"ERROR: Ghostscript failed with exit code {exc.returncode}.", file=sys.stderr)
        sys.exit(1)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Rebuild a PDF with full font embedding and subsetting for pre-press compliance."
    )
    parser.add_argument("input_pdf", help="Path to the input PDF file")
    parser.add_argument("output_pdf", help="Path to the output press-ready PDF file")
    args = parser.parse_args()

    embed_fonts(args.input_pdf, args.output_pdf)


if __name__ == "__main__":
    main()