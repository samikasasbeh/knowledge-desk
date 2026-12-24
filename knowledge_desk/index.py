"""Persistent Chroma index with optional expansion from children to parents."""

import json
from hashlib import sha256

from langchain_chroma import Chroma
from langchain_core.documents import Document

from .config import STATE_DIR, embedding_signature, make_embeddings
from .ingestion import SPLIT_SETTINGS, load_documents, split_documents

MANIFEST = STATE_DIR / "index.json"


def _write_json(path, value):
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding="utf-8")
    temporary.replace(path)


def build_index(paths: list[str], urls: list[str]) -> dict:
    documents = load_documents(paths, urls)
    if not documents:
        raise ValueError("No readable text was found in the supplied sources.")
    signature = embedding_signature()
    payload = {"embedding": signature, "split": SPLIT_SETTINGS,
               "documents": [d.model_dump() for d in documents]}
    fingerprint = sha256(json.dumps(payload, sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:20]
    parents, children, ids = split_documents(documents)
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    collection = "desk_" + fingerprint
    store = Chroma(collection_name=collection, persist_directory=str(STATE_DIR / "chroma"),
                   embedding_function=make_embeddings(), collection_metadata={"hnsw:space": "cosine"})
    # Chroma limits the number of records in a single batch.
    for start in range(0, len(children), 100):
        store.add_documents(children[start:start + 100], ids=ids[start:start + 100])
    _write_json(STATE_DIR / f"parents-{fingerprint}.json", parents)
    manifest = {"collection": collection, "fingerprint": fingerprint, "embedding": signature,
                "documents": len(documents), "parents": len(parents), "children": len(children)}
    _write_json(MANIFEST, manifest)
    return manifest


class KnowledgeIndex:
    def __init__(self):
        if not MANIFEST.exists():
            raise ValueError("No index found. Run: python -m knowledge_desk index")
        manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
        if manifest["embedding"] != embedding_signature():
            raise ValueError("Embedding configuration changed. Rebuild the index with the index command.")
        self.store = Chroma(collection_name=manifest["collection"],
                            persist_directory=str(STATE_DIR / "chroma"), embedding_function=make_embeddings())
        self.parents = json.loads((STATE_DIR / f"parents-{manifest['fingerprint']}.json").read_text(encoding="utf-8"))

    def search(self, query: str, k: int = 3, expand_parents: bool = False) -> list[Document]:
        if k < 1:
            raise ValueError("k must be at least 1")
        children = self.store.as_retriever(search_kwargs={"k": k}).invoke(query)
        if not expand_parents:
            return children
        results, seen = [], set()
        for child in children:
            parent_id = child.metadata.get("parent_id")
            if parent_id in self.parents and parent_id not in seen:
                parent = self.parents[parent_id]
                results.append(Document(page_content=parent["text"], metadata=parent["metadata"]))
                seen.add(parent_id)
        return results


def source_label(doc: Document) -> str:
    source = str(doc.metadata.get("source", "unknown source"))
    page = doc.metadata.get("page")
    return f"{source} (page {page + 1})" if isinstance(page, int) else source


def format_context(docs: list[Document]) -> tuple[str, list[str]]:
    sources = [source_label(doc) for doc in docs]
    context = "\n\n".join(f"[{i}] {source}\n{doc.page_content}" for i, (doc, source) in enumerate(zip(docs, sources), 1))
    return context, sources
