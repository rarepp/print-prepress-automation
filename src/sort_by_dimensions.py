import argparse
import os
from pypdf import PdfReader, PdfWriter

PT_TO_MM = 0.352778


def analyze_and_split(pdf_path: str, out_dir: str, stats_only: bool = False) -> None:
    if not os.path.exists(pdf_path):
        raise FileNotFoundError(f"Input PDF not found: {pdf_path}")

    reader = PdfReader(pdf_path)
    num_pages = len(reader.pages)
    if num_pages == 0:
        print("The PDF contains 0 pages.")
        return

    total_width, total_height, total_area = 0.0, 0.0, 0.0
    groups: dict[tuple[int, int], list[int]] = {}

    for i, page in enumerate(reader.pages):
        w_pt = float(page.mediabox.width)
        h_pt = float(page.mediabox.height)
        total_width += w_pt
        total_height += h_pt
        total_area += abs(w_pt * h_pt)

        size_mm = (round(w_pt * PT_TO_MM), round(h_pt * PT_TO_MM))
        groups.setdefault(size_mm, []).append(i)

    avg_w_mm = (total_width / num_pages) * PT_TO_MM
    avg_h_mm = (total_height / num_pages) * PT_TO_MM
    print(f"Total pages: {num_pages}")
    print(f"Average page size: {avg_w_mm:.1f} x {avg_h_mm:.1f} mm")
    print(f"Total page area: {total_area * PT_TO_MM ** 2 / 1_000_000:.3f} m2")

    if stats_only:
        for (w, h), pages in groups.items():
            area_m2 = sum(
                abs(float(reader.pages[i].mediabox.width) * float(reader.pages[i].mediabox.height))
                for i in pages
            ) * PT_TO_MM ** 2 / 1_000_000
            print(f"  - {w}x{h} mm: {len(pages)} page(s), {area_m2:.3f} m2")
        return

    os.makedirs(out_dir, exist_ok=True)
    for (w, h), pages in groups.items():
        writer = PdfWriter()
        for p in pages:
            writer.add_page(reader.pages[p])

        out_path = os.path.join(out_dir, f"{w}x{h}_mm.pdf")
        with open(out_path, "wb") as f:
            writer.write(f)
        print(f"Created: {out_path} ({len(pages)} pages)")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Analyze PDF page dimensions in mm and partition mixed-size batches by format."
    )
    parser.add_argument("input_pdf", help="Path to the input PDF file")
    parser.add_argument("-o", "--out-dir", default="output_sorted", help="Output directory for split PDFs")
    parser.add_argument("--stats-only", action="store_true", help="Print dimension statistics without splitting files")
    args = parser.parse_args()

    analyze_and_split(args.input_pdf, args.out_dir, args.stats_only)


if __name__ == "__main__":
    main()
