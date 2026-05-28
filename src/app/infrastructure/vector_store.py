"""ChromaDB vector store infrastructure.

Handles creation, persistence, and retrieval of the vector store backed by
Albion Online wiki documents. Uses a sentinel file to avoid re-indexing
documents on every server restart.
"""

from langchain_chroma import Chroma
from langchain_openai import OpenAIEmbeddings
from langchain_community.document_loaders import DirectoryLoader, TextLoader
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_core.vectorstores import VectorStoreRetriever

from app.core.config.settings import (
    CHROMA_COLLECTION_NAME,
    EMBEDDING_MODEL,
    MAX_RETRIEVED_DOCS,
    VECTOR_STORE_DIR,
    WIKI_DOCS_DIR,
)

_vector_store: Chroma | None = None


def _build_embeddings() -> OpenAIEmbeddings:
    """Instantiate the OpenAI embedding model."""
    return OpenAIEmbeddings(model=EMBEDDING_MODEL)


def _load_wiki_documents() -> list[Document]:
    """Load and chunk all Markdown wiki documents from WIKI_DOCS_DIR.

    Documents are split into 500-character chunks with 50-character overlap
    to improve retrieval relevance.
    """
    loader = DirectoryLoader(
        str(WIKI_DOCS_DIR),
        glob="**/*.md",
        loader_cls=TextLoader,
        loader_kwargs={"encoding": "utf-8"},
    )
    raw_docs = loader.load()
    splitter = RecursiveCharacterTextSplitter(chunk_size=500, chunk_overlap=50)
    chunks: list[Document] = splitter.split_documents(raw_docs)
    return chunks


def _get_or_create_store() -> Chroma:
    """Return the singleton Chroma vector store, creating it if necessary.

    On first run, loads and indexes all wiki documents into ChromaDB and
    writes a sentinel file so subsequent starts skip re-indexing.
    """
    global _vector_store

    if _vector_store is not None:
        return _vector_store

    embeddings: OpenAIEmbeddings = _build_embeddings()
    persist_path = str(VECTOR_STORE_DIR)

    store = Chroma(
        collection_name=CHROMA_COLLECTION_NAME,
        embedding_function=embeddings,
        persist_directory=persist_path,
    )

    sentinel = VECTOR_STORE_DIR / ".chroma_initialized"
    if not sentinel.exists():
        documents = _load_wiki_documents()
        if documents:
            store.add_documents(documents)
            sentinel.touch()

    _vector_store = store
    return _vector_store


def get_retriever() -> VectorStoreRetriever:
    """Return a retriever configured to return the top-K most relevant documents."""
    store = _get_or_create_store()
    return store.as_retriever(search_kwargs={"k": MAX_RETRIEVED_DOCS})
