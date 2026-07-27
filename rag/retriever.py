from __future__ import annotations

import re
from pathlib import Path

from langchain_core.documents import Document
from langchain_core.retrievers import BaseRetriever
from langchain_core.runnables import RunnableConfig

KNOWLEDGE_PATH = Path(__file__).resolve().parents[1] / "data" / "knowledge"


class KnowledgeRetriever(BaseRetriever):
    """Small deterministic retriever suitable for a transparent portfolio demo."""

    documents: list[Document]
    k: int = 3

    def _get_relevant_documents(
        self,
        query: str,
        *,
        run_manager: object | None = None,
    ) -> list[Document]:
        query_terms = _tokens(query)
        ranked = []
        for document in self.documents:
            document_terms = _tokens(document.page_content)
            overlap = query_terms & document_terms
            score = len(overlap) / max(len(query_terms), 1)
            if overlap:
                ranked.append((score, document))
        ranked.sort(key=lambda item: item[0], reverse=True)
        return [
            Document(
                page_content=document.page_content,
                metadata={**document.metadata, "retrieval_score": round(score, 3)},
            )
            for score, document in ranked[: self.k]
        ]

    def invoke(
        self,
        input: str,
        config: RunnableConfig | None = None,
        **kwargs: object,
    ) -> list[Document]:
        return super().invoke(input, config=config, **kwargs)


def load_knowledge_documents(path: Path = KNOWLEDGE_PATH) -> list[Document]:
    documents = []
    for file_path in sorted(path.glob("*.md")):
        text = file_path.read_text(encoding="utf-8")
        title = text.splitlines()[0].lstrip("# ").strip()
        documents.append(
            Document(
                page_content=text,
                metadata={"source": file_path.name, "title": title},
            )
        )
    if not documents:
        raise FileNotFoundError(f"No knowledge documents found in {path}.")
    return documents


def _tokens(text: str) -> set[str]:
    return {
        token
        for token in re.findall(r"[a-z0-9]+", text.lower())
        if len(token) > 2
    }
