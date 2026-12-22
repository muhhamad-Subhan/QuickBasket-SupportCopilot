"""Load, index and search the supplied QuickBasket help pages."""

from __future__ import annotations

import re
from pathlib import Path

from langchain_core.documents import Document
from langchain_core.embeddings import Embeddings
from langchain_qdrant import QdrantVectorStore
from langchain_text_splitters import RecursiveCharacterTextSplitter
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, VectorParams


def load_help_pages(folder: str | Path = 'data/help') -> list[Document]:
    """Load each Markdown page with its filename and first heading."""
    pages = []
    for path in sorted(Path(folder).glob('*.md')):
        content = path.read_text(encoding='utf-8')
        match = re.search(r'^#\s+(.+)$', content, re.MULTILINE)
        title = match.group(1).strip() if match else path.stem
        pages.append(Document(page_content=content, metadata={'file': path.name, 'title': title}))
    return pages


def split_pages(pages: list[Document], max_chars: int = 800) -> list[Document]:
    """Split pages by section and size while retaining their source labels."""
    if max_chars <= 0:
        raise ValueError('max_chars must be positive.')
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=max_chars, chunk_overlap=min(80, max_chars // 4)
    )
    chunks = []
    for page in pages:
        sections = re.split(r'^##\s+(.+)$', page.page_content, flags=re.MULTILINE)
        title = page.metadata['title']
        pairs = [(title, sections[0])]
        pairs.extend(zip(sections[1::2], sections[2::2]))
        for heading, body in pairs:
            body = body.strip()
            if not body or body == f'# {title}':
                continue
            metadata = {**page.metadata, 'heading': heading.strip(),
                        'source': f'{title} › {heading.strip()}'}
            chunks.extend(Document(page_content=text, metadata=metadata.copy())
                          for text in splitter.split_text(body))
    return chunks


def build_index(
    client: QdrantClient,
    embeddings: Embeddings,
    collection: str = 'quickbasket_help',
    folder: str | Path = 'data/help',
) -> dict[str, int]:
    """Replace the help collection with the current pages."""
    pages = load_help_pages(folder)
    chunks = split_pages(pages)
    dimension = len(embeddings.embed_query('QuickBasket help'))
    if client.collection_exists(collection):
        client.delete_collection(collection)
    client.create_collection(collection, vectors_config=VectorParams(size=dimension, distance=Distance.COSINE))
    if chunks:
        QdrantVectorStore(client=client, collection_name=collection, embedding=embeddings).add_documents(chunks)
    return {'pages': len(pages), 'chunks': len(chunks)}


class HelpSearch:
    """Search the indexed help pages with a minimum similarity score."""

    def __init__(self, client: QdrantClient, embeddings: Embeddings,
                 collection: str = 'quickbasket_help', min_score: float = 0.6):
        self.client = client
        self.embeddings = embeddings
        self.collection = collection
        self.min_score = min_score

    def search(self, query: str) -> dict:
        """Return up to three matching passages, or a clear unavailable result."""
        try:
            store = QdrantVectorStore(client=self.client, collection_name=self.collection,
                                      embedding=self.embeddings)
            matches = store.similarity_search_with_score(query, k=3)
            matches = sorted(matches, key=lambda item: item[1], reverse=True)
            if not matches or matches[0][1] < self.min_score:
                return {'found': False, 'results': [], 'error': None}
            results = [{'text': doc.page_content, 'source': doc.metadata['source'],
                        'file': doc.metadata['file'], 'score': float(score)}
                       for doc, score in matches[:3]]
            return {'found': True, 'results': results, 'error': None}
        except Exception:
            return {'found': False, 'results': [], 'error': 'Help search is unavailable.'}
