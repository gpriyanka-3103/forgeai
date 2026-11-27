from llm import chat
from ingest import load_documents, chunk_documents, Retriever

print(chat([{"role": "user", "content": "Say OK"}]))
docs = load_documents("docs_hr")
chunks = chunk_documents(docs)
print(len(docs), "docs,", len(chunks), "chunks")
if chunks:
    print(Retriever(chunks).search("annual leave days")[0])