# M02 S08: retrieval
"""Retrieval (Stage 8+)."""
import threading
from pathlib import Path

from langchain_core.documents import Document
from langchain_core.tools import tool
from langchain_core.vectorstores import InMemoryVectorStore
from langchain_openai import OpenAIEmbeddings

from app import config

# M02 S08
POLICY_DIR = Path(__file__).resolve().parent.parent / "data" / "policies"


# M02 S08: split every policy file into overlapping character chunks, keeping the source file name
def load_chunks(folder=POLICY_DIR, size=800, overlap=150) -> list[Document]:
    docs = []
    overlap = min(overlap, size // 4)          # keeps the step positive for small chunk sizes
    for path in sorted(Path(folder).glob("*.md")):
        text = path.read_text()
        for i in range(0, len(text), size - overlap):
            docs.append(Document(text[i:i + size], metadata={"source": path.name, "start": i}))
    return docs


# M02 S08: one vector store per chunk size, built lazily (the chunk-size experiment needs several;
# building at import time would call the embeddings API in tests that never retrieve)
_stores: dict[int, InMemoryVectorStore] = {}
_lock = threading.Lock()


# M02 S08
def get_store(chunk_size: int | None = None) -> InMemoryVectorStore:
    size = chunk_size or config.get("chunk_size")
    with _lock:
        if size not in _stores:
            store = InMemoryVectorStore(OpenAIEmbeddings(model="text-embedding-3-small"))
            store.add_documents(load_chunks(size=size))
            _stores[size] = store
        return _stores[size]


# M02 S08: workflow RAG uses this directly; k and chunk size come from the versioned config (M04 S16)
def retrieve_docs(query: str, k: int | None = None, chunk_size: int | None = None) -> list[dict]:
    k = k or config.get("retrieval_k")
    return [{"source": d.metadata["source"], "text": d.page_content}
            for d in get_store(chunk_size).similarity_search(query, k=k)]


# M02 S08: agentic RAG — the agent decides when and what to search
@tool
def search_policies(query: str) -> list[dict]:
    """Search university regulations (withdrawal, credit load, prerequisites, probation, grading,
    graduation, attendance, registration...). Returns passages with their source file names."""
    return retrieve_docs(query)
