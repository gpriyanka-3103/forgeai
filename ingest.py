import os, csv, re
from pypdf import PdfReader
from rank_bm25 import BM25Okapi

def load_documents(folder):
    docs = []  # list of (filename, text)
    for name in sorted(os.listdir(folder)):
        path = os.path.join(folder, name)
        low = name.lower()
        if low.endswith(".pdf"):
            text = "\n".join((p.extract_text() or "") for p in PdfReader(path).pages)
        elif low.endswith(".csv"):
            with open(path, encoding="utf-8") as f:
                rows = list(csv.DictReader(f))
            text = "\n".join("; ".join(f"{k}: {v}" for k, v in r.items()) for r in rows)
        elif low.endswith((".txt", ".md")):
            with open(path, encoding="utf-8") as f:
                text = f.read()
        else:
            continue
        docs.append((name, text))
    return docs

def chunk_documents(docs, size=150, overlap=30):
    chunks = []
    for name, text in docs:
        label = os.path.splitext(name)[0].replace("_", " ")
        words = text.split()
        step = max(1, size - overlap)
        for i in range(0, max(1, len(words)), step):
            piece = " ".join(words[i:i + size])
            if piece.strip():
                chunks.append({"id": f"{name}#{len(chunks)}", "source": name,
                               "text": f"[{label}] {piece}"})
    return chunks

def tokenize(s):
    out = []
    for w in re.findall(r"[a-z0-9]+", s.lower()):
        if len(w) > 3 and w.endswith("s") and not w.endswith("ss"):
            w = w[:-1]          # tiny stemmer: parts -> part, claims -> claim
        out.append(w)
    return out

class Retriever:
    def __init__(self, chunks):
        self.chunks = chunks
        self.bm25 = BM25Okapi([tokenize(c["text"]) for c in chunks])

    def search(self, query, top_k=4):
        scores = self.bm25.get_scores(tokenize(query))
        ranked = sorted(range(len(scores)), key=lambda i: scores[i], reverse=True)[:top_k]
        return [dict(self.chunks[i], score=float(scores[i])) for i in ranked]