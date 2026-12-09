"""Checker agent: looks for names in the text extracted by the reader agent.

Usage:
    python checker_agent.py extracted.json --names names.txt          # search a list
    python checker_agent.py extracted.json --auto                     # detect names
    python checker_agent.py extracted.json --names names.txt --auto   # both

Search ignores capitals and accents ("jose" matches "José") and matches whole
words only. Results are written to report.csv and report.md.
"""
import argparse
import csv
import json
import re
import unicodedata
from pathlib import Path


def normalize(text: str) -> str:
    """Lowercase and strip accents, keeping the same length for position mapping."""
    out = []
    for ch in text:
        base = unicodedata.normalize("NFD", ch)[0]
        out.append(base.lower())
    return "".join(out)


def load_names(path: Path) -> list[str]:
    lines = path.read_text(encoding="utf-8").splitlines()
    return [l.strip() for l in lines if l.strip() and not l.startswith("#")]


def snippet(text: str, start: int, end: int, width: int = 50) -> str:
    s = text[max(0, start - width): end + width].replace("\n", " ")
    return re.sub(r"\s+", " ", s).strip()


def search_names(texts: dict, names: list[str]) -> list[dict]:
    hits = []
    for name in names:
        pattern = re.compile(r"(?<!\w)" + re.escape(normalize(name)) + r"(?!\w)")
        for fname, pages in texts.items():
            for i, page in enumerate(pages, start=1):
                norm = normalize(page)
                for m in pattern.finditer(norm):
                    hits.append({"name": name, "file": fname, "page": i,
                                 "context": snippet(page, m.start(), m.end())})
    return hits


# Two to three capitalized words in a row, e.g. "Jean Dupont", "Maria Garcia".
NAME_RE = re.compile(r"\b([A-ZÀ-Ý][a-zà-ÿ'’-]+(?:\s+[A-ZÀ-Ý][a-zà-ÿ'’-]+){1,2})\b")
# Capitalized words that are not part of a person's name (extend as needed).
# If any word of a candidate is in this set, the candidate is skipped.
STOPWORDS = {
    # document vocabulary
    "service", "agreement", "technical", "report", "meeting", "notes", "annex", "payment",
    "terms", "billed", "description", "recommendation", "conclusion", "action", "attendees",
    "contact", "approved", "invoice", "deliverables", "contract", "amount", "page", "table",
    # common sentence starters
    "this", "the", "that", "these", "those", "any", "all", "no", "our", "your", "we", "it",
    # months and days
    "january", "february", "march", "april", "may", "june", "july", "august", "september",
    "october", "november", "december", "monday", "tuesday", "wednesday", "thursday",
    "friday", "saturday", "sunday",
    # organisations
    "corp", "logistics", "inc", "ltd", "llc", "sarl", "sas", "company", "group",
    # places
    "france", "toulouse", "paris",
}


def detect_names(texts: dict, known: set[str]) -> list[dict]:
    """Heuristic detection of person-like names (2-3 capitalized words in a row).

    `known` holds already-searched names (normalized); they are skipped here to
    avoid duplicates. Results are suggestions: always review them.
    """
    hits, seen = [], set()
    for fname, pages in texts.items():
        for i, page in enumerate(pages, start=1):
            flat = re.sub(r"\s+", " ", page)
            for m in NAME_RE.finditer(flat):
                cand = m.group(1)
                words = [normalize(w) for w in cand.split()]
                if any(w in STOPWORDS for w in words):
                    continue
                if len(set(words)) < len(words) or normalize(cand) in known:
                    continue
                key = (normalize(cand), fname, i, m.start())
                if key in seen:
                    continue
                seen.add(key)
                hits.append({"name": cand, "file": fname, "page": i,
                             "context": snippet(flat, m.start(), m.end())})
    return hits


def write_reports(hits: list[dict], names: list[str], texts: dict, out_dir: Path) -> None:
    with open(out_dir / "report.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["name", "file", "page", "context"])
        w.writeheader()
        w.writerows(hits)

    lines = ["# Name check report", ""]
    if names:
        lines += ["## Searched names", "", "| Name | Found | Files |", "|---|---|---|"]
        for n in names:
            files = sorted({h["file"] for h in hits if h["name"] == n})
            lines.append(f"| {n} | {'yes' if files else 'no'} | {', '.join(files) or '-'} |")
        lines.append("")
    lines += ["## Occurrences", ""]
    for h in hits:
        lines.append(f"- **{h['name']}** - {h['file']}, page {h['page']}: \"...{h['context']}...\"")
    clean = [f for f in texts if not any(h["file"] == f for h in hits)]
    if clean:
        lines += ["", "## Files with no match", ""] + [f"- {f}" for f in clean]
    (out_dir / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description="Check names in extracted PDF text.")
    parser.add_argument("extracted", type=Path, help="JSON file made by reader_agent.py")
    parser.add_argument("--names", type=Path, help="text file with one name per line")
    parser.add_argument("--auto", action="store_true", help="also detect person-like names")
    parser.add_argument("-o", "--out-dir", type=Path, default=Path("."))
    args = parser.parse_args()

    if not args.names and not args.auto:
        parser.error("give --names FILE and/or --auto")

    texts = json.loads(args.extracted.read_text(encoding="utf-8"))
    names = load_names(args.names) if args.names else []
    hits = search_names(texts, names) if names else []
    if args.auto:
        hits += detect_names(texts, {normalize(n) for n in names})

    args.out_dir.mkdir(parents=True, exist_ok=True)
    write_reports(hits, names, texts, args.out_dir)
    print(f"[checker] {len(hits)} occurrence(s) in {len({h['file'] for h in hits})} file(s)"
          f" -> {args.out_dir / 'report.md'}, report.csv")


if __name__ == "__main__":
    main()
