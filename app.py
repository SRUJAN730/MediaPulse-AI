# app.py
"""
MediaPulse AI - Streamlit demo (no backend)
Simple local app to paste text, upload files, or use a local sample PDF,
then produce a summary, sentiment estimate, topic tags, and CSV download.

Author: Generated for user (Shreshika / Srujan)
"""

import streamlit as st
from collections import Counter
import math
import re
import io

# Optional imports (try to import, but app will still work without them)
try:
    import PyPDF2
except Exception:
    PyPDF2 = None

try:
    import pandas as pd
except Exception:
    pd = None

# -------------------------
# Configuration / branding
# -------------------------
st.set_page_config(page_title="MediaPulse AI — Clarity from Chaos", layout="wide")
HEADER = "MediaPulse AI"
SUBHEADER = "Clarity from chaos — a simple local media intelligence demo"
EXAMPLE_LOCAL_PDF = r"C:\Users\sruja\Downloads\Assignment 6 Take 2.pdf"  # user-provided path in this session

# -------------------------
# Small helper data
# -------------------------
SIMPLE_STOPWORDS = {
    "the","and","is","in","to","of","a","for","on","that","with","as","was","are",
    "by","it","at","from","an","be","this","which","or","have","has","but","not",
    "they","their","we","our","you","your","i","he","she","his","her","its","will"
}

POS_LEXICON = {"good","great","positive","improve","improved","love","like","successful","success","benefit","benefits","better","best","excellent","promising","gain"}
NEG_LEXICON = {"bad","worse","worst","negative","fail","failed","problem","problems","risk","risks","loss","decline","concern","concerns","poor","issue","issues"}

# -------------------------
# Text utilities
# -------------------------
def simple_tokenize(text):
    text = text.lower()
    words = re.findall(r"\b[a-z0-9']+\b", text)
    return words

def sentence_split(text):
    # Very simple sentence splitter
    sentences = re.split(r'(?<=[\.\?\!])\s+', text.strip())
    return [s.strip() for s in sentences if len(s.strip())>0]

def score_words(words):
    freq = Counter(w for w in words if w not in SIMPLE_STOPWORDS)
    return freq

def summarize_text(text, max_sentences=3):
    if not text or len(text.strip())==0:
        return ""
    sentences = sentence_split(text)
    if len(sentences) <= max_sentences:
        return "\n".join(sentences)
    words = simple_tokenize(text)
    freq = score_words(words)
    # score sentences by sum of word freq
    sent_scores = []
    for s in sentences:
        s_words = simple_tokenize(s)
        if len(s_words)==0:
            sent_scores.append((s, 0.0))
            continue
        score = sum(freq.get(w,0) for w in s_words) / (len(s_words)**0.5)
        sent_scores.append((s, score))
    # pick top sentences preserving order
    top = sorted(sent_scores, key=lambda x: x[1], reverse=True)[:max_sentences]
    top_set = set([t[0] for t in top])
    summary_sentences = [s for s in sentences if s in top_set]
    return "\n".join(summary_sentences)

def estimate_sentiment(text):
    words = simple_tokenize(text)
    pos = sum(1 for w in words if w in POS_LEXICON)
    neg = sum(1 for w in words if w in NEG_LEXICON)
    if pos==0 and neg==0:
        return "Neutral", {"positive_count":pos,"negative_count":neg}
    if pos > neg:
        score = (pos - neg) / max(1, pos+neg)
        return f"Positive ({score:.2f})", {"positive_count":pos,"negative_count":neg}
    if neg > pos:
        score = (neg - pos) / max(1, pos+neg)
        return f"Negative ({score:.2f})", {"positive_count":pos,"negative_count":neg}
    return "Neutral (balanced)", {"positive_count":pos,"negative_count":neg}

def extract_topics(text, top_n=5):
    words = [w for w in simple_tokenize(text) if w not in SIMPLE_STOPWORDS and not w.isnumeric()]
    freq = Counter(words)
    common = [w for w,_ in freq.most_common(top_n)]
    return common

# -------------------------
# File text extraction helpers
# -------------------------
def extract_text_from_pdf_bytes(bytes_data):
    if PyPDF2 is None:
        return None, "PyPDF2 not installed. Install with `pip install PyPDF2` to read PDFs."
    try:
        reader = PyPDF2.PdfReader(io.BytesIO(bytes_data))
        pages = []
        for p in reader.pages:
            try:
                pages.append(p.extract_text() or "")
            except Exception:
                # fallback
                continue
        return "\n".join(pages), None
    except Exception as e:
        return None, f"PDF read error: {e}"

def extract_text_from_local_pdf_path(path):
    if PyPDF2 is None:
        return None, "PyPDF2 not installed. Install with `pip install PyPDF2` to read PDFs."
    try:
        with open(path, "rb") as f:
            data = f.read()
        return extract_text_from_pdf_bytes(data)
    except FileNotFoundError:
        return None, f"Local file not found: {path}"
    except Exception as e:
        return None, f"Error reading local file: {e}"

# -------------------------
# Streamlit UI
# -------------------------
st.markdown(f"# {HEADER}")
st.markdown(f"**{SUBHEADER}**")
st.markdown("---")

with st.sidebar:
    st.markdown("### Try MediaPulse AI")
    st.markdown("Paste text, upload a file, or pick the sample local PDF (only works when you run locally).")
    st.markdown("Outputs: summary, sentiment, topics, CSV download.")
    st.markdown("---")
    st.markdown("**Quick tips**")
    st.markdown("- Paste a news paragraph or paste multiple items separated by `---`")
    st.markdown("- Upload PDF/text files or use the example local PDF path")
    st.markdown("---")
    st.markdown("**Local example PDF path** (provided):")
    st.code(EXAMPLE_LOCAL_PDF, language="text")

# Main input controls
input_type = st.radio("Input type", ("Paste text", "Upload file", "Use local sample PDF (local only)"))

text_items = []
raw_input = ""

if input_type == "Paste text":
    raw_input = st.text_area("Paste text (use '---' on a line alone to separate multiple items)", height=220)
    if raw_input:
        # split into multiple items using '---' separator
        parts = [p.strip() for p in re.split(r'^\s*---\s*$', raw_input, flags=re.MULTILINE) if p.strip()]
        text_items = parts

elif input_type == "Upload file":
    uploaded = st.file_uploader("Upload a text or PDF file (you can upload multiple files)", type=["txt","pdf"], accept_multiple_files=True)
    if uploaded:
        for f in uploaded:
            fname = f.name
            if fname.lower().endswith(".pdf"):
                pdf_text, err = extract_text_from_pdf_bytes(f.read())
                if err:
                    st.warning(f"Could not extract PDF text from {fname}: {err}")
                else:
                    text_items.append(pdf_text.strip())
            else:
                try:
                    txt = f.read().decode("utf-8")
                except Exception:
                    try:
                        txt = f.read().decode("latin-1")
                    except Exception:
                        txt = ""
                if txt:
                    text_items.append(txt.strip())

else:  # local sample PDF
    st.info("This will try to read the local sample file path on your machine. Works only if you're running locally and the file exists.")
    if st.button("Load local PDF text"):
        pdf_text, err = extract_text_from_local_pdf_path(EXAMPLE_LOCAL_PDF)
        if err:
            st.error(err)
        else:
            text_items = [pdf_text.strip()]

# Controls for analysis
st.markdown("---")
cols = st.columns([1,1,1,1])
max_items_to_analyze = cols[0].number_input("Max items to analyze", min_value=1, max_value=50, value=5)
summary_sentences = cols[1].slider("Summary sentences / item", min_value=1, max_value=6, value=3)
include_topics = cols[2].checkbox("Include topic tagging", value=True)
run_button = cols[3].button("Analyze")

# Storage for results
results = []

# Run analysis if requested
if run_button:
    if not text_items:
        st.warning("No input provided. Paste text, upload a file, or load the local example and try again.")
    else:
        n_to_run = min(len(text_items), max_items_to_analyze)
        st.info(f"Analyzing {n_to_run} item(s)...")
        progress = st.progress(0)
        for idx, item in enumerate(text_items[:n_to_run], start=1):
            # Basic clean
            text = item.strip()
            if not text:
                continue
            # Summary
            summary = summarize_text(text, max_sentences=summary_sentences)
            # sentiment
            sentiment_label, sentiment_stats = estimate_sentiment(text)
            # topics
            topics = extract_topics(text, top_n=6) if include_topics else []
            results.append({
                "index": idx,
                "original_text": text,
                "summary": summary,
                "sentiment": sentiment_label,
                "positive_count": sentiment_stats.get("positive_count",0),
                "negative_count": sentiment_stats.get("negative_count",0),
                "topics": ", ".join(topics)
            })
            progress.progress(math.floor((idx/n_to_run)*100))
        progress.empty()
        st.success("Analysis finished.")

# Show results if any
if results:
    st.markdown("## Results")
    for r in results:
        st.markdown(f"### Item {r['index']}")
        st.markdown("**Summary:**")
        st.info(r["summary"] or "_(no summary generated)_")
        st.markdown("**Sentiment:**")
        st.write(r["sentiment"])
        st.markdown("**Topics:**")
        st.write(r["topics"] or "_(no topics)_")
        with st.expander("Show original text"):
            st.write(r["original_text"][:10000])  # limit long displays

    # CSV download
    if pd is not None:
        df = pd.DataFrame(results)
        csv_bytes = df.to_csv(index=False).encode("utf-8")
        st.download_button("Download results as CSV", csv_bytes, file_name="mediapulse_results.csv", mime="text/csv")
    else:
        # fallback CSV (manual)
        csv_lines = []
        headers = ["index","summary","sentiment","positive_count","negative_count","topics"]
        csv_lines.append(",".join(headers))
        for r in results:
            row = [
                str(r["index"]),
                '"' + (r["summary"].replace('"','""') if r["summary"] else "") + '"',
                '"' + r["sentiment"] + '"',
                str(r["positive_count"]),
                str(r["negative_count"]),
                '"' + r["topics"].replace('"','""') + '"'
            ]
            csv_lines.append(",".join(row))
        csv_content = "\n".join(csv_lines).encode("utf-8")
        st.download_button("Download results as CSV (no pandas)", csv_content, file_name="mediapulse_results.csv", mime="text/csv")

# Footer / notes
st.markdown("---")
st.markdown("**Notes & next steps**")
st.markdown("- This app is intentionally simple and runs entirely locally (no backend).")
st.markdown("- For higher-quality summaries you can connect to transformer models (Hugging Face / OpenAI) — that requires API keys and backend calls.")
st.markdown("- To improve sentiment/topic detection, you can install `nltk`, `spacy`, or use an ML model. Ask me and I'll help integrate.")
st.markdown("")

st.markdown("© MediaPulse AI — Clarity from Chaos")
