"""Web interface for the document agents.

Run with:
    streamlit run app.py
"""
import io
from pathlib import Path

import pandas as pd
import streamlit as st

from checker_agent import detect_names, normalize, search_names
from reader_agent import read_folder, read_pdf

HERE = Path(__file__).parent

st.set_page_config(page_title="Document name checker", page_icon="🔎", layout="wide")

st.title("🔎 Document name checker")
st.caption("A reader agent extracts the text of your PDFs. A checker agent looks for names in it.")

# ---------------------------------------------------------------- sidebar
with st.sidebar:
    st.header("1. Documents")
    source = st.radio("Source", ["Upload PDFs", "Folder on this computer"], label_visibility="collapsed")
    uploads, folder = [], None
    if source == "Upload PDFs":
        uploads = st.file_uploader("PDF files", type="pdf", accept_multiple_files=True)
    else:
        folder = st.text_input("Folder path", value=str(HERE / "documents"))

    st.header("2. Names")
    default_names = ""
    names_file = HERE / "names.txt"
    if names_file.exists():
        default_names = "\n".join(
            l for l in names_file.read_text(encoding="utf-8").splitlines()
            if l.strip() and not l.startswith("#")
        )
    names_text = st.text_area("One name per line", value=default_names, height=180)
    auto = st.checkbox("Also detect other names automatically", value=False,
                       help="Looks for 2-3 capitalized words in a row. It is a guess: review the results.")

    run = st.button("Run check", type="primary", width="stretch")

# ---------------------------------------------------------------- run
if run:
    names = [n.strip() for n in names_text.splitlines() if n.strip()]
    if not names and not auto:
        st.warning("Enter at least one name, or tick automatic detection.")
        st.stop()

    texts, problems = {}, []
    with st.spinner("Reader agent: extracting text..."):
        if source == "Upload PDFs":
            for f in uploads:
                try:
                    texts[f.name] = read_pdf(io.BytesIO(f.getvalue()))
                except Exception as exc:
                    problems.append(f"{f.name}: {exc}")
        else:
            p = Path(folder).expanduser()
            if not p.is_dir():
                st.error(f"Folder not found: {p}")
                st.stop()
            texts = read_folder(p)

    if not texts:
        st.warning("No PDF to read. Upload files or check the folder path.")
        st.stop()

    with st.spinner("Checker agent: searching names..."):
        hits = search_names(texts, names) if names else []
        if auto:
            hits += detect_names(texts, {normalize(n) for n in names})

    st.session_state["result"] = {"texts": texts, "names": names, "hits": hits, "problems": problems}

# ---------------------------------------------------------------- results
res = st.session_state.get("result")
if not res:
    st.info("Add documents and names in the sidebar, then click **Run check**.")
    st.stop()

texts, names, hits = res["texts"], res["names"], res["hits"]
for msg in res["problems"]:
    st.error(f"Could not read {msg}")

empty = [f for f, pages in texts.items() if not any(p.strip() for p in pages)]
if empty:
    st.warning("No text found in: " + ", ".join(empty) + " (scanned images? They need OCR first).")

df = pd.DataFrame(hits, columns=["name", "file", "page", "context"])
matched_files = set(df["file"]) if not df.empty else set()

c1, c2, c3, c4 = st.columns(4)
c1.metric("Documents read", len(texts))
c2.metric("Pages", sum(len(p) for p in texts.values()))
c3.metric("Occurrences", len(df))
c4.metric("Files with a match", f"{len(matched_files)} / {len(texts)}")

tab1, tab2, tab3 = st.tabs(["Summary", "Occurrences", "Files"])

with tab1:
    if names:
        st.subheader("Searched names")
        rows = []
        for n in names:
            sub = df[df["name"] == n]
            rows.append({
                "Name": n,
                "Found": "✅ yes" if len(sub) else "❌ no",
                "Occurrences": len(sub),
                "Files": ", ".join(sorted(sub["file"].unique())) or "-",
            })
        st.dataframe(pd.DataFrame(rows), width="stretch", hide_index=True)
    if not df.empty:
        detected = df[~df["name"].isin(names)]
        if not detected.empty:
            st.subheader("Detected automatically")
            st.caption("Suggestions only: check them.")
            summary = (detected.groupby("name")
                       .agg(Occurrences=("file", "size"), Files=("file", lambda s: ", ".join(sorted(set(s)))))
                       .reset_index().rename(columns={"name": "Name"}))
            st.dataframe(summary, width="stretch", hide_index=True)

with tab2:
    if df.empty:
        st.info("No occurrence found.")
    else:
        f1, f2 = st.columns(2)
        pick_names = f1.multiselect("Filter by name", sorted(df["name"].unique()))
        pick_files = f2.multiselect("Filter by file", sorted(df["file"].unique()))
        view = df
        if pick_names:
            view = view[view["name"].isin(pick_names)]
        if pick_files:
            view = view[view["file"].isin(pick_files)]
        st.dataframe(view.rename(columns=str.capitalize), width="stretch", hide_index=True)
        st.download_button("Download CSV", view.to_csv(index=False).encode("utf-8"),
                           file_name="report.csv", mime="text/csv")

with tab3:
    rows = [{"File": f, "Pages": len(p),
             "Occurrences": int((df["file"] == f).sum()) if not df.empty else 0,
             "Result": "✅ match" if f in matched_files else "— no match"} for f, p in texts.items()]
    st.dataframe(pd.DataFrame(rows), width="stretch", hide_index=True)
    with st.expander("View extracted text"):
        choice = st.selectbox("File", list(texts))
        for i, page in enumerate(texts[choice], start=1):
            st.markdown(f"**Page {i}**")
            st.text(page or "(no text)")
