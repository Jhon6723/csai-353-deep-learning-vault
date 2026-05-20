from langchain_chroma import Chroma
from langchain_community.embeddings import HuggingFaceEmbeddings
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


def _build_embeddings() -> HuggingFaceEmbeddings:
    return HuggingFaceEmbeddings(model_name=EMBEDDING_MODEL)


def _load_wiki_documents() -> list[Document]:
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
    global _vector_store

    if _vector_store is not None:
        return _vector_store

    embeddings = _build_embeddings()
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
    store = _get_or_create_store()
    return store.as_retriever(search_kwargs={"k": MAX_RETRIEVED_DOCS})
