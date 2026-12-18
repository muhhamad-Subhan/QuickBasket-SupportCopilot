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
