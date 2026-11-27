from ingest import load_documents, chunk_documents, Retriever
from groundability import topic_coverage

for folder, topics in [
    ("docs_ship", ["spare parts", "ship spare parts", "supplier terms", "lead time",
                   "cost comparison", "customs duty", "import tax"]),
    ("docs_hr", ["annual leave", "notice period", "travel allowance",
                 "health insurance claims", "stock options"]),
]:
    r = Retriever(chunk_documents(load_documents(folder)))
    print("==", folder)
    for t in topics:
        c = topic_coverage(t, r)
        print(f"  [{c['status']:13}] {c['coverage']:.2f}  {t}")