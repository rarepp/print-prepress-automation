import argparse
import os
import tempfile
import pymupdf # PyMuPDF
from PIL import Image


def flatten_and_merge(input_dir: str, output_pdf: str, dpi: int = 200) -> None:
    if not os.path.isdir(input_dir):
        raise FileNotFoundError(f"Input folder not found: {input_dir}")

    pdf_files = sorted(f for f in os.listdir(input_dir) if f.lower().endswith(".pdf"))
    if not pdf_files:
        print(f"No PDF files found in '{input_dir}'.")
        return

    with tempfile.TemporaryDirectory() as tmp_dir:
        jpg_paths = []
        for pdf_file in pdf_files:
            pdf_path = os.path.join(input_dir, pdf_file)
            print(f"Rasterizing {pdf_file} at {dpi} DPI...")
            doc = pymupdf.open(pdf_path)

            for i, page in enumerate(doc):
                pix = page.get_pixmap(dpi=dpi)
                jpg_path = os.path.join(tmp_dir, f"{os.path.splitext(pdf_file)[0]}_page{i+1:04d}.jpg")
                pix.save(jpg_path)
                jpg_paths.append(jpg_path)

            doc.close()

        print(f"Merging {len(jpg_paths)} rasterized page(s) into {output_pdf}...")
        images = [Image.open(p).convert("RGB") for p in jpg_paths]
        images[0].save(output_pdf, save_all=True, append_images=images[1:])
        for img in images:
            img.close()

    print(f"Done! Combined flattened PDF saved as: {output_pdf}")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Rasterize a folder of PDFs to high-DPI images and merge them into a single flattened PDF."
    )
    parser.add_argument("input_dir", help="Folder containing input PDF files")
    parser.add_argument("-o", "--output", default="combined_flattened.pdf", help="Output merged PDF filename")
    parser.add_argument("--dpi", type=int, default=200, help="Rasterization resolution in DPI (default: 200)")
    args = parser.parse_args()

    flatten_and_merge(args.input_dir, args.output, args.dpi)


if __name__ == "__main__":
    main()