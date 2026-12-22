"""Offline checks for help page indexing and search."""

from pathlib import Path

import pytest
from langchain_core.documents import Document

from copilot.knowledge import HelpSearch, build_index, load_help_pages, split_pages
from tests.fakes import fake_embeddings, memory_qdrant


def test_K1_pages_have_titles():
    pages = load_help_pages()
    assert len(pages) == 20
    assert all(page.metadata['file'] and page.metadata['title'] for page in pages)


def test_K2_chunks_keep_source_and_size():
    page = Document(page_content='# Title\n\n## Heading\n' + 'word ' * 250,
                    metadata={'file': 'test.md', 'title': 'Title'})
    chunks = split_pages([page])
    assert len(chunks) > 1
    assert all(len(chunk.page_content) <= 800 for chunk in chunks)
    assert all(chunk.metadata['source'] == 'Title › Heading' for chunk in chunks)


def test_K2b_exact_size():
    page = Document(page_content='# Title\n## Heading\n' + 'x' * 800,
                    metadata={'file': 'test.md', 'title': 'Title'})
    assert len(split_pages([page])) == 1


def test_K3_index_and_query_use_embeddings():
    embeddings = fake_embeddings()
    client = memory_qdrant()
    counts = build_index(client, embeddings)
    result = HelpSearch(client, embeddings, min_score=-1).search('delivery fee')
    assert counts['pages'] == 20 and result['found']


def test_K4_collection_and_K5_rebuild():
    client = memory_qdrant()
    embeddings = fake_embeddings()
    first = build_index(client, embeddings, collection='test_help')
    second = build_index(client, embeddings, collection='test_help')
    assert first == second
    assert client.count('test_help', exact=True).count == first['chunks']


def test_K6_ranked_results():
    client, embeddings = memory_qdrant(), fake_embeddings()
    build_index(client, embeddings)
    result = HelpSearch(client, embeddings, min_score=-1).search('delivery fees')
    assert 1 <= len(result['results']) <= 3
    assert all({'text', 'source', 'file', 'score'} <= row.keys() for row in result['results'])
    scores = [row['score'] for row in result['results']]
    assert scores == sorted(scores, reverse=True)


def test_K7_cutoff_and_boundary():
    from unittest.mock import patch

    client, embeddings = memory_qdrant(), fake_embeddings()
    build_index(client, embeddings)
    search = HelpSearch(client, embeddings, min_score=0.6)
    for score, found in [(0.59, False), (0.60, True), (0.61, True)]:
        doc = Document(page_content='help', metadata={'source': 'Title › Heading', 'file': 'a.md'})
        with patch('copilot.knowledge.QdrantVectorStore.similarity_search_with_score',
                   return_value=[(doc, score)]):
            assert search.search('question')['found'] is found


def test_K8_unavailable_store():
    result = HelpSearch(object(), fake_embeddings()).search('delivery')
    assert result['found'] is False and result['results'] == [] and result['error']


def test_K5_local_rebuild_removes_old_points(tmp_path):
    from qdrant_client import QdrantClient

    pages = tmp_path / 'help'
    pages.mkdir()
    (pages / 'one.md').write_text('# One\n\n## Topic\nFirst answer.', encoding='utf-8')
    client = QdrantClient(path=str(tmp_path / 'vectors'))
    try:
        first = build_index(client, fake_embeddings(), folder=pages)
        (pages / 'one.md').write_text('# One\n\n## Topic\nSecond answer.', encoding='utf-8')
        second = build_index(client, fake_embeddings(), folder=pages)
        assert client.count('quickbasket_help', exact=True).count == second['chunks'] == first['chunks']
    finally:
        client.close()
    reopened = QdrantClient(path=str(tmp_path / 'vectors'))
    try:
        points, _ = reopened.scroll('quickbasket_help', limit=10, with_payload=True)
        assert len(points) == second['chunks']
        assert all(point.payload['page_content'] == 'Second answer.' for point in points)
    finally:
        reopened.close()


def test_K7_configured_cutoff_rejects_lahore_example(monkeypatch):
    from unittest.mock import patch

    monkeypatch.setenv('MIN_SCORE', '0.70')
    client, embeddings = memory_qdrant(), fake_embeddings()
    try:
        build_index(client, embeddings)
        search = HelpSearch(client, embeddings)
        doc = Document(page_content='Delivery areas', metadata={'source': 'Areas', 'file': '02.md'})
        with patch('copilot.knowledge.QdrantVectorStore.similarity_search_with_score',
                   return_value=[(doc, 0.6787)]):
            assert search.search('Do you have a shop in Lahore?')['found'] is False
        with patch('copilot.knowledge.QdrantVectorStore.similarity_search_with_score',
                   return_value=[(doc, 0.7318)]):
            assert search.search('How much is delivery?')['found'] is True
        with patch('copilot.knowledge.QdrantVectorStore.similarity_search_with_score',
                   return_value=[(doc, 0.7541)]):
            assert search.search('doodh kharab tha, wapas kar sakte hain?')['found'] is True
    finally:
        client.close()
