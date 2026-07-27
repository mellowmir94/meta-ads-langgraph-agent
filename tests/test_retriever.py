from rag.retriever import KnowledgeRetriever, load_knowledge_documents


def test_retrieves_relevant_playbook_with_source_metadata() -> None:
    retriever = KnowledgeRetriever(documents=load_knowledge_documents(), k=2)

    documents = retriever.invoke("zero leads verify tracking attribution CRM")

    assert documents
    assert any(document.metadata["source"] == "campaign_playbook.md" for document in documents)
    assert all(document.metadata["retrieval_score"] > 0 for document in documents)
