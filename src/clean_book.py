import argparse
import os
import tempfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import cv2
import img2pdf
import numpy as np
import pypdfium2 as pdfium

DPI = 300

# Tuning knobs (ink amount: 0 = paper, 1 = black)
NOISE_CUT = 0.12   # raise if background is still speckled, lower if thin strokes vanish
INK_FULL = 0.85    # lower = darker text
MIN_LOCAL = 0.30   # lower = stronger boost of faded areas (but more noise)


def deskew_gray(gray: np.ndarray, max_angle: float = 4.0) -> np.ndarray:
    """Find the angle that gives the sharpest horizontal text lines."""
    small = cv2.resize(gray, None, fx=0.25, fy=0.25, interpolation=cv2.INTER_AREA)
    bw = cv2.adaptiveThreshold(small, 255, cv2.ADAPTIVE_THRESH_MEAN_C,
                               cv2.THRESH_BINARY_INV, 31, 15)
    h, w = bw.shape
    bw = bw[h // 12: -h // 12, w // 12: -w // 12]  # ignore scanner borders
    h, w = bw.shape

    def score(angle):
        M = cv2.getRotationMatrix2D((w / 2, h / 2), angle, 1.0)
        rows = cv2.warpAffine(bw, M, (w, h)).sum(axis=1, dtype=np.float64)
        return np.sum(np.diff(rows) ** 2)

    best = max(np.arange(-max_angle, max_angle + 0.01, 0.5), key=score)
    best = max(np.arange(best - 0.4, best + 0.41, 0.1), key=score)
    if abs(best) < 0.15:
        return gray

    h, w = gray.shape
    M = cv2.getRotationMatrix2D((w / 2, h / 2), float(best), 1.0)
    return cv2.warpAffine(gray, M, (w, h), flags=cv2.INTER_CUBIC,
                          borderMode=cv2.BORDER_REPLICATE)


def _local_max(img: np.ndarray, kernel: int, blur: float) -> np.ndarray:
    """Smooth local maximum, computed at 1/4 size for speed."""
    h, w = img.shape
    small = cv2.resize(img, (w // 4, h // 4), interpolation=cv2.INTER_AREA)
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (kernel, kernel))
    small = cv2.dilate(small, k)
    small = cv2.GaussianBlur(small, (0, 0), blur)
    return cv2.resize(small, (w, h), interpolation=cv2.INTER_LINEAR)


def enhance_page(gray: np.ndarray, mode: str = "clean_gray") -> np.ndarray:
    gray = deskew_gray(gray)
    g = cv2.GaussianBlur(gray, (0, 0), 0.7).astype(np.float32)

    # 1. Divide out paper colour and gutter shadow
    bg = _local_max(g, kernel=13, blur=6)
    ink = np.clip(1.0 - g / np.maximum(bg, 1.0), 0.0, 1.0)

    # 2. Boost faded regions according to the darkest ink nearby
    local = _local_max(ink, kernel=25, blur=12)
    ink = np.clip(ink - NOISE_CUT, 0, None) / (np.maximum(local, MIN_LOCAL) - NOISE_CUT)

    # 3. Final levels: paper goes to pure white
    ink = np.clip(ink / INK_FULL, 0.0, 1.0)
    out = ((1.0 - ink) * 255).astype(np.uint8)

    if mode == "clean_bw":
        return cv2.threshold(out, 150, 255, cv2.THRESH_BINARY)[1]

    soft = cv2.GaussianBlur(out, (0, 0), 1.0)
    return cv2.addWeighted(out, 1.5, soft, -0.5, 0)


def render_page(pdf_path: str, page_idx: int) -> np.ndarray:
    doc = pdfium.PdfDocument(pdf_path)
    page = doc[page_idx]
    gray = np.array(page.render(scale=DPI / 72).to_pil().convert("L"))
    page.close()
    doc.close()
    return gray


def _render_and_clean_page(args):
    pdf_path, page_idx, out_dir, mode = args
    cleaned = enhance_page(render_page(pdf_path, page_idx), mode=mode)
    out_path = Path(out_dir) / f"p{page_idx + 1:04d}.png"
    cv2.imwrite(str(out_path), cleaned, [cv2.IMWRITE_PNG_COMPRESSION, 6])
    return str(out_path)


def preview_page(input_pdf: str, page_number: int, output_png: str = "preview.png",
                 mode: str = "clean_gray") -> None:
    """Clean a single page (1-based) to check the tuning knobs."""
    if not os.path.exists(input_pdf):
        raise FileNotFoundError(f"Input PDF not found: {input_pdf}")

    doc = pdfium.PdfDocument(input_pdf)
    num_pages = len(doc)
    doc.close()
    if not 1 <= page_number <= num_pages:
        raise ValueError(f"Page {page_number} is out of range (1-{num_pages}).")

    cv2.imwrite(output_png, enhance_page(render_page(input_pdf, page_number - 1), mode=mode))
    print(f"Saved {output_png}")


def clean_pdf(input_pdf: str, output_pdf: str, mode: str = "clean_gray", workers: int = 4) -> None:
    if not os.path.exists(input_pdf):
        raise FileNotFoundError(f"Input PDF not found: {input_pdf}")

    doc = pdfium.PdfDocument(input_pdf)
    num_pages = len(doc)
    doc.close()
    if num_pages == 0:
        print("The PDF contains 0 pages.")
        return

    with tempfile.TemporaryDirectory() as tmp:
        tasks = [(input_pdf, i, tmp, mode) for i in range(num_pages)]
        pngs = []
        with ProcessPoolExecutor(max_workers=workers) as ex:
            for idx, path in enumerate(ex.map(_render_and_clean_page, tasks), start=1):
                pngs.append(path)
                if idx % 25 == 0 or idx == num_pages:
                    print(f"Processed {idx}/{num_pages} PDF pages")

        layout = img2pdf.get_fixed_dpi_layout_fun((DPI, DPI))
        Path(output_pdf).write_bytes(img2pdf.convert(pngs, layout_fun=layout))
        print(f"Saved {output_pdf} ({num_pages} pages)")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Deskew and clean a scanned book PDF (removes paper colour and gutter shadow, boosts faded text)."
    )
    parser.add_argument("input_pdf", help="Path to the scanned PDF")
    parser.add_argument("output_pdf", nargs="?", help="Output PDF (default: <input>_clean.pdf)")
    parser.add_argument("--mode", choices=["clean_gray", "clean_bw"], default="clean_gray", help="Output style")
    parser.add_argument("--workers", type=int, default=4, help="Parallel processes (default: 4)")
    parser.add_argument("--preview", type=int, metavar="PAGE", help="Only clean this page and save preview.png")
    args = parser.parse_args()

    if args.preview is not None:
        preview_page(args.input_pdf, args.preview, mode=args.mode)
        return

    output_pdf = args.output_pdf or f"{os.path.splitext(args.input_pdf)[0]}_clean.pdf"
    clean_pdf(args.input_pdf, output_pdf, mode=args.mode, workers=args.workers)


if __name__ == "__main__":
    main()
