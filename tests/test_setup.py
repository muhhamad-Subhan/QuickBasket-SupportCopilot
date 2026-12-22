"""Setup checks required by the QuickBasket project contract."""

from __future__ import annotations

import json

from langchain_core.tools import tool
from langchain.agents import create_agent

from copilot.config import _settings, store_today
from tests.fakes import FakeChatModel


def test_setup_data_files_load_expected_record_counts() -> None:
    with open("data/orders.json", encoding="utf-8") as orders_file:
        orders = json.load(orders_file)
    with open("data/products.json", encoding="utf-8") as products_file:
        products = json.load(products_file)

    assert len(orders) == 25
    assert len(products) == 20


def test_setup_fake_model_calls_one_tool_inside_agent() -> None:
    @tool
    def add_numbers(left: int, right: int) -> int:
        """Add two integers."""
        return left + right

    model = FakeChatModel(
        [
            {"tool": "add_numbers", "args": {"left": 2, "right": 3}},
            "The result is 5.",
        ]
    )
    agent = create_agent(model, [add_numbers])

    result = agent.invoke({"messages": [{"role": "user", "content": "Add 2 and 3."}]})

    assert result["messages"][-1].content == "The result is 5."
    assert len(model.received_messages) == 2


def test_setup_store_date_comes_from_environment(monkeypatch) -> None:
    monkeypatch.setenv("STORE_TODAY", "2026-12-21")

    assert store_today() == "2026-12-21"


def test_setup_loads_local_environment_file(tmp_path, monkeypatch) -> None:
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)
    monkeypatch.delenv("MODEL", raising=False)
    monkeypatch.delenv("REQUESTS_PER_MINUTE", raising=False)
    (tmp_path / ".env.local").write_text(
        "GOOGLE_API_KEY=test-key\nMODEL=google_genai:test-model\nREQUESTS_PER_MINUTE=6\n",
        encoding="utf-8",
    )

    assert _settings() == ("test-key", "google_genai:test-model", 6)


def test_P3_rag_check(monkeypatch, capsys):
    from copilot import config
    from tests.fakes import fake_embeddings, memory_qdrant

    monkeypatch.setattr(config, 'get_embeddings', fake_embeddings)
    monkeypatch.setattr(config, 'get_vector_client', memory_qdrant)
    config.rag_check()
    output = capsys.readouterr().out
    assert '64' in output and 'Qdrant OK' in output


def test_P4_offline_fakes():
    from tests.fakes import fake_embeddings, memory_qdrant

    embeddings = fake_embeddings()
    assert embeddings.embed_query('hello') == embeddings.embed_query('hello')
    client = memory_qdrant()
    assert client.get_collections().collections == []
    client.close()


def test_P5_runtime_storage_ignored():
    from pathlib import Path

    ignored = Path('.gitignore').read_text(encoding='utf-8').splitlines()
    assert 'db/' in ignored and 'qdrant_data/' in ignored


def test_P1_phase_two_dependencies():
    import tomllib

    with open('pyproject.toml', 'rb') as project:
        dependencies = tomllib.load(project)['project']['dependencies']
    names = {dependency.split('>=')[0] for dependency in dependencies}
    assert {'langchain', 'langgraph', 'langchain-qdrant', 'langchain-text-splitters',
            'fastapi', 'uvicorn', 'httpx'} <= names


def test_P2_phase_two_settings_are_listed():
    from pathlib import Path

    lines = Path('.env.example').read_text(encoding='utf-8').splitlines()
    settings = {line.split('=', 1)[0] for line in lines if '=' in line and not line.startswith('#')}
    assert {'EMBEDDING_MODEL', 'EMBEDDING_DIM', 'QDRANT_URL', 'QDRANT_API_KEY',
            'QDRANT_PATH', 'QDRANT_COLLECTION', 'MIN_SCORE', 'DB_PATH',
            'FRONTEND_ORIGIN', 'MAX_MESSAGES_PER_10_MIN'} <= settings
