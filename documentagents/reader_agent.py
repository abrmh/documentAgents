"""Reader agent: extracts the text of every PDF in a folder, page by page.

Usage:
    python reader_agent.py documents/ -o extracted.json
"""
import argparse
import json
from pathlib import Path

from pypdf import PdfReader


def read_pdf(source) -> list[str]:
    """Return the text of each page of a PDF (one string per page).

    `source` can be a file path or a file-like object (e.g. an uploaded file).
    """
    reader = PdfReader(str(source) if isinstance(source, Path) else source)
    return [(page.extract_text() or "") for page in reader.pages]


def read_folder(folder: Path) -> dict[str, list[str]]:
    """Read all PDFs in a folder (recursively). Keys are relative file paths."""
    result = {}
    for pdf in sorted(folder.rglob("*.pdf")):
        try:
            result[str(pdf.relative_to(folder))] = read_pdf(pdf)
        except Exception as exc:  # unreadable or encrypted file
            print(f"[reader] could not read {pdf}: {exc}")
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description="Extract text from PDFs.")
    parser.add_argument("folder", type=Path, help="folder containing PDF files")
    parser.add_argument("-o", "--output", type=Path, default=Path("extracted.json"))
    args = parser.parse_args()

    texts = read_folder(args.folder)
    args.output.write_text(json.dumps(texts, ensure_ascii=False, indent=2), encoding="utf-8")
    pages = sum(len(p) for p in texts.values())
    print(f"[reader] {len(texts)} PDF(s), {pages} page(s) -> {args.output}")
    empty = [f for f, p in texts.items() if not any(t.strip() for t in p)]
    if empty:
        print(f"[reader] warning: no text found (scanned images? needs OCR): {', '.join(empty)}")


if __name__ == "__main__":
    main()
