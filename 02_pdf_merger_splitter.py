# ============================================================
# PROJECT 2: PDF Merger / Splitter
# Requires: pip install PyPDF2 fpdf2
# ============================================================

import os
import sys

def check_install(package):
    try:
        __import__(package)
        return True
    except ImportError:
        print(f"  📦 Installing {package}...")
        import subprocess
        r = subprocess.run([sys.executable, "-m", "pip", "install", package], capture_output=True)
        return r.returncode == 0

def merge_pdfs(pdf_list, output_path):
    from PyPDF2 import PdfMerger
    merger = PdfMerger()
    for pdf in pdf_list:
        if os.path.exists(pdf):
            merger.append(pdf)
            print(f"  ✅ Added: {os.path.basename(pdf)}")
        else:
            print(f"  ⚠️  Not found: {pdf}")
    merger.write(output_path)
    merger.close()
    size = os.path.getsize(output_path) / 1024
    print(f"\n  ✅ Merged PDF saved: {output_path} ({size:.1f} KB)")

def split_pdf(input_path, output_dir):
    from PyPDF2 import PdfReader, PdfWriter
    os.makedirs(output_dir, exist_ok=True)
    reader = PdfReader(input_path)
    total = len(reader.pages)
    print(f"  📄 Total pages: {total}")
    base = os.path.splitext(os.path.basename(input_path))[0]
    for i, page in enumerate(reader.pages):
        writer = PdfWriter()
        writer.add_page(page)
        out = os.path.join(output_dir, f"{base}_page_{i+1:03d}.pdf")
        with open(out, "wb") as f:
            writer.write(f)
        print(f"  ✅ Page {i+1}/{total}: {os.path.basename(out)}")
    print(f"\n  ✅ Split into {total} files in: {output_dir}")

def split_range(input_path, start, end, output_path):
    from PyPDF2 import PdfReader, PdfWriter
    reader = PdfReader(input_path)
    total = len(reader.pages)
    start = max(1, start)
    end = min(total, end)
    writer = PdfWriter()
    for i in range(start - 1, end):
        writer.add_page(reader.pages[i])
    with open(output_path, "wb") as f:
        writer.write(f)
    print(f"  ✅ Extracted pages {start}-{end} to: {output_path}")

def rotate_pdf(input_path, degrees, output_path):
    from PyPDF2 import PdfReader, PdfWriter
    reader = PdfReader(input_path)
    writer = PdfWriter()
    for page in reader.pages:
        page.rotate(degrees)
        writer.add_page(page)
    with open(output_path, "wb") as f:
        writer.write(f)
    print(f"  ✅ Rotated {degrees}° → {output_path}")

def get_info(pdf_path):
    from PyPDF2 import PdfReader
    reader = PdfReader(pdf_path)
    meta = reader.metadata or {}
    print(f"\n  📋 PDF Information: {os.path.basename(pdf_path)}")
    print(f"  {'─'*45}")
    print(f"  Pages:    {len(reader.pages)}")
    print(f"  Title:    {meta.get('/Title', 'N/A')}")
    print(f"  Author:   {meta.get('/Author', 'N/A')}")
    print(f"  Subject:  {meta.get('/Subject', 'N/A')}")
    print(f"  Creator:  {meta.get('/Creator', 'N/A')}")
    size = os.path.getsize(pdf_path) / 1024
    print(f"  Size:     {size:.1f} KB")
    print(f"  Encrypted:{reader.is_encrypted}")

def add_watermark(input_path, watermark_text, output_path):
    """Add text watermark to each page."""
    try:
        from fpdf import FPDF
        from PyPDF2 import PdfReader, PdfWriter
        import io

        # Create watermark PDF
        pdf = FPDF()
        pdf.add_page()
        pdf.set_font("Helvetica", size=60)
        pdf.set_text_color(200, 200, 200)
        pdf.set_xy(30, 120)
        pdf.rotate(45, x=105, y=148)
        pdf.cell(0, 0, watermark_text)
        wm_bytes = pdf.output()
        wm_reader = PdfReader(io.BytesIO(bytes(wm_bytes)))
        wm_page = wm_reader.pages[0]

        reader = PdfReader(input_path)
        writer = PdfWriter()
        for page in reader.pages:
            page.merge_page(wm_page)
            writer.add_page(page)
        with open(output_path, "wb") as f:
            writer.write(f)
        print(f"  ✅ Watermarked PDF saved: {output_path}")
    except Exception as e:
        print(f"  ❌ Watermark error: {e}")

def main():
    print("=" * 50)
    print("       📄 PDF MERGER / SPLITTER")
    print("=" * 50)

    if not check_install("PyPDF2"):
        print("  ❌ Could not install PyPDF2. Run: pip install PyPDF2")
        return

    while True:
        print("\n  1. 🔗 Merge multiple PDFs")
        print("  2. ✂️  Split PDF (all pages)")
        print("  3. 📄 Extract page range")
        print("  4. 🔄 Rotate PDF")
        print("  5. ℹ️  Get PDF info")
        print("  6. 💧 Add watermark")
        print("  7. 🚪 Quit")
        choice = input("\nChoose: ").strip()

        if choice == "1":
            print("  Enter PDF paths (one per line, 'done' to finish):")
            pdfs = []
            while True:
                p = input("  PDF: ").strip()
                if p.lower() == "done": break
                pdfs.append(p)
            if pdfs:
                out = input("  Output filename (e.g. merged.pdf): ").strip() or "merged.pdf"
                merge_pdfs(pdfs, out)

        elif choice == "2":
            path = input("  PDF path: ").strip()
            out_dir = input("  Output folder (default: split_output): ").strip() or "split_output"
            try:
                split_pdf(path, out_dir)
            except Exception as e:
                print(f"  ❌ Error: {e}")

        elif choice == "3":
            path = input("  PDF path: ").strip()
            try:
                start = int(input("  Start page: "))
                end = int(input("  End page: "))
                out = input("  Output filename: ").strip() or "extracted.pdf"
                split_range(path, start, end, out)
            except (ValueError, Exception) as e:
                print(f"  ❌ Error: {e}")

        elif choice == "4":
            path = input("  PDF path: ").strip()
            try:
                deg = int(input("  Degrees (90/180/270): "))
                out = input("  Output filename: ").strip() or "rotated.pdf"
                rotate_pdf(path, deg, out)
            except Exception as e:
                print(f"  ❌ Error: {e}")

        elif choice == "5":
            path = input("  PDF path: ").strip()
            try:
                get_info(path)
            except Exception as e:
                print(f"  ❌ Error: {e}")

        elif choice == "6":
            path = input("  PDF path: ").strip()
            text = input("  Watermark text: ").strip() or "CONFIDENTIAL"
            out = input("  Output filename: ").strip() or "watermarked.pdf"
            check_install("fpdf2")
            add_watermark(path, text, out)

        elif choice == "7":
            print("\n  👋 Bye!"); break
        else:
            print("  Invalid choice!")

if __name__ == "__main__":
    main()
