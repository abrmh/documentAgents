# documentAgents

Two small agents that check PDF documents for names.

| Agent | File | Job |
|---|---|---|
| Reader | `reader_agent.py` | Extracts the text of every PDF in a folder, page by page |
| Checker | `checker_agent.py` | Looks for names in that text and writes a report |

`run.py` runs both in sequence.

## Setup

```
pip install -r requirements.txt
```

## Usage

### Web interface (easiest)

```
streamlit run app.py
```

A page opens in your browser: upload PDFs (or give a folder path), type the names, click **Run check**. Results show in tabs (summary, occurrences with filters, files) and can be downloaded as CSV.

### Command line

Search a list of names (edit `names.txt`, one name per line):

```
python run.py documents --names names.txt
```

Also detect person-like names automatically (heuristic, review the results):

```
python run.py documents --names names.txt --auto
python run.py documents --auto
```

Output goes to `output/`:
- `report.md`: summary table, every occurrence with file, page and context, files with no match
- `report.csv`: the same occurrences, for Excel
- `extracted.json`: the text extracted by the reader

## Notes

- Search ignores capitals and accents and matches whole words only.
- Scanned PDFs (images without text) need OCR first; the reader warns when it finds no text.
- Auto-detect looks for 2-3 capitalized words in a row. Add words to `STOPWORDS` in `checker_agent.py` to remove false positives.
- `documents/` contains fictional test PDFs.
