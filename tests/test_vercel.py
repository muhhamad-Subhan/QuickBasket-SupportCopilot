"""Exercise the deployment entrypoint without network access."""
import runpy

from fastapi.testclient import TestClient
from langchain_core.embeddings import Embeddings

from copilot import api, config
from copilot.knowledge import HelpSearch, load_help_pages, split_pages
from tests.fakes import FakeChatModel


class OfflineQuery(Embeddings):
    def embed_documents(self, texts):
        # LangChain probes the vector dimension when opening the collection.
        assert texts == ["dummy_text"]
        return [self.vector]

    def embed_query(self, text):
        return self.vector


def test_vercel_bundled_help(monkeypatch, tmp_path):
    for key in ("QDRANT_URL", "QDRANT_API_KEY", "DB_PATH", "GOOGLE_API_KEY"):
        monkeypatch.delenv(key, raising=False)
    monkeypatch.setattr(config, "load_dotenv", lambda *args: None)
    monkeypatch.setattr("tempfile.gettempdir", lambda: str(tmp_path))
    monkeypatch.setattr(api, "get_model", lambda: FakeChatModel([]))
    embeddings = OfflineQuery()
    monkeypatch.setattr(config, "get_embeddings", lambda: embeddings)
    entry = runpy.run_module("vercel_app")
    with TestClient(entry["app"]) as client:
        assert client.get("/api/health").json() == {"status": "ok"}
        assert client.get("/").status_code == 200
        assert client.get("/static/market.jpg").status_code == 200
        assert client.post("/api/login", json={"customer_id": "C-101", "last4": "4567"}).status_code == 200
    assert (tmp_path / "quickbasket.db").exists()
    search = entry["search"]
    assert isinstance(search, HelpSearch)
    points, cursor = search.client.scroll(search.collection, limit=1000, with_vectors=True)
    assert cursor is None
    assert len(points) == len(split_pages(load_help_pages())) == 53
    embeddings.vector = points[0].vector
    assert len(embeddings.vector) == 768
    result = search.search("offline query")
    assert result["results"][0]["text"] == points[0].payload["page_content"]
    search.client.close()
