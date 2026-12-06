# M02 S08: retrieval (RAG)
import pytest
from app.rag import load_chunks


# M02 S08
def test_chunks_keep_sources():
    chunks = load_chunks(size=800)
    sources = {c.metadata["source"] for c in chunks}
    assert len(sources) >= 10 and "withdrawal.md" in sources
    assert all(len(c.page_content) <= 800 for c in chunks)


# M02 S08
@pytest.mark.llm
def test_retrieval_finds_withdrawal_policy():
    from app.rag import retrieve_docs
    hits = retrieve_docs("deadline to withdraw from a course")
    assert any("withdraw" in h["source"] for h in hits)
