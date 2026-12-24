"""Load documents and divide them into parent passages and searchable children."""

from hashlib import sha256
from pathlib import Path

from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter

from .config import ROOT

PARENT_SIZE, PARENT_OVERLAP = 1800, 200
CHILD_SIZE, CHILD_OVERLAP = 400, 60
SPLIT_SETTINGS = [PARENT_SIZE, PARENT_OVERLAP, CHILD_SIZE, CHILD_OVERLAP]


def load_documents(paths: list[str], urls: list[str]) -> list[Document]:
    from langchain_community.document_loaders import PyPDFLoader, TextLoader, WebBaseLoader

    files = []
    for raw in paths:
        path = Path(raw).expanduser().resolve()
        if not path.exists():
            raise FileNotFoundError(f"Document path does not exist: {path}")
        if path.is_dir():
            files.extend(sorted(p for p in path.rglob("*") if p.is_file() and p.suffix.lower() in {".txt", ".md", ".pdf"}))
        else:
            files.append(path)

    documents = []
    for path in dict.fromkeys(files):
        if path.suffix.lower() == ".pdf":
            loaded = PyPDFLoader(str(path)).load()
        elif path.suffix.lower() in {".txt", ".md"}:
            loaded = TextLoader(str(path), encoding="utf-8").load()
        else:
            raise ValueError(f"Unsupported file type: {path.suffix}")
        source = str(path.relative_to(ROOT)) if path.is_relative_to(ROOT) else str(path)
        for doc in loaded:
            doc.metadata["source"] = source
        documents.extend(loaded)

    for url in dict.fromkeys(urls):
        if not url.startswith(("https://", "http://")):
            raise ValueError("Web sources must use http:// or https://")
        documents.extend(WebBaseLoader(web_paths=[url]).load())

    # Chroma metadata values must be simple scalar values.
    return [Document(page_content=d.page_content, metadata={
        str(k): v if isinstance(v, (str, int, float, bool)) else str(v)
        for k, v in d.metadata.items() if v is not None
    }) for d in documents if d.page_content.strip()]


def split_documents(documents: list[Document]):
    parent_splitter = RecursiveCharacterTextSplitter(chunk_size=PARENT_SIZE, chunk_overlap=PARENT_OVERLAP)
    child_splitter = RecursiveCharacterTextSplitter(chunk_size=CHILD_SIZE, chunk_overlap=CHILD_OVERLAP)
    parents, children, child_ids = {}, [], []
    for number, parent in enumerate(parent_splitter.split_documents(documents)):
        parent_id = sha256(f"{number}:{parent.metadata}:{parent.page_content}".encode()).hexdigest()
        parents[parent_id] = {"text": parent.page_content, "metadata": parent.metadata}
        for child_number, child in enumerate(child_splitter.split_documents([parent])):
            child.metadata["parent_id"] = parent_id
            children.append(child)
            child_ids.append(sha256(f"{parent_id}:{child_number}".encode()).hexdigest())
    return parents, children, child_ids
