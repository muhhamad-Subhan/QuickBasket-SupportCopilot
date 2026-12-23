"""Offline scripted chat model for setup and agent tests."""

from __future__ import annotations

from typing import Any

from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import AIMessage, BaseMessage
from langchain_core.outputs import ChatGeneration, ChatResult


def fake_embeddings():
    """Return deterministic offline embeddings."""
    from langchain_core.embeddings import DeterministicFakeEmbedding

    return DeterministicFakeEmbedding(size=64)


def memory_qdrant():
    """Return a fresh in-memory vector client."""
    from qdrant_client import QdrantClient

    return QdrantClient(':memory:')


class FakeHelpSearch:
    """Return scripted help results, a scripted error, or raise."""

    def __init__(self, results=None, error=None, raises=None):
        self.results = results or []
        self.error = error
        self.raises = raises
        self.queries = []

    def search(self, query):
        self.queries.append(query)
        if self.raises is not None:
            raise self.raises
        return {
            "found": bool(self.results) and not self.error,
            "results": [] if self.error else list(self.results),
            "error": self.error,
        }


class FakeTicketDesk:
    """Minimal Phase 2 ticket desk for offline agent and API tests."""

    def __init__(self):
        self.tickets = {}

    def create(
        self,
        customer_id,
        reason,
        summary,
        category="other",
        priority=None,
        order_id=None,
        chat_summary="",
        refund=None,
    ):
        for ticket in self.tickets.values():
            same_order = order_id is not None and ticket["order_id"] == order_id
            same_reason = order_id is None and ticket["reason"] == reason
            if (
                ticket["customer_id"] == customer_id
                and ticket["status"] == "open"
                and (same_order or same_reason)
            ):
                ticket["note"] += f" | {summary}"
                return {
                    "ok": True,
                    "ticket_id": ticket["ticket_id"],
                    "status": ticket["status"],
                    "existing": True,
                }
        priorities = {"safety": "urgent", "legal": "high", "refund_review": "high",
                      "chat_flagged": "high"}
        ticket_id = f"T-{len(self.tickets) + 1:04d}"
        self.tickets[ticket_id] = {
            "ticket_id": ticket_id,
            "customer_id": customer_id,
            "reason": reason,
            "summary": summary,
            "category": category,
            "priority": priority or priorities.get(reason, "normal"),
            "status": "open",
            "order_id": order_id,
            "staff_reply": "",
            "note": "",
            "refund": refund,
        }
        return {"ok": True, "ticket_id": ticket_id, "status": "open", "existing": False}

    def for_customer(self, customer_id):
        return [
            {
                "ticket_id": ticket["ticket_id"],
                "status": ticket["status"],
                "summary": ticket["summary"],
                "order_id": ticket["order_id"],
                "staff_reply": ticket["staff_reply"],
            }
            for ticket in self.tickets.values()
            if ticket["customer_id"] == customer_id
        ]


class _FakeStructuredOutput:
    """Return the next scripted object as structured output."""

    def __init__(self, model, schema):
        self.model = model
        self.schema = schema

    def invoke(self, messages, config=None, **kwargs: Any):
        self.model.received_messages.append(list(messages))
        if not self.model.responses:
            raise AssertionError("FakeChatModel has no scripted response remaining.")
        response = self.model.responses.pop(0)
        if isinstance(response, self.schema):
            return response
        if isinstance(response, dict):
            return self.schema(**response)
        raise TypeError("Scripted structured responses must be a schema object or dict.")


class FakeChatModel(BaseChatModel):
    """Return scripted text or tool calls and record each received message list."""

    responses: list[Any]
    received_messages: list[list[BaseMessage]]

    def __init__(self, responses: list[Any]):
        super().__init__(responses=list(responses), received_messages=[])

    @property
    def _llm_type(self) -> str:
        return "quickbasket-scripted-fake"

    def bind_tools(self, tools: Any, **kwargs: Any) -> FakeChatModel:
        return self

    def with_structured_output(self, schema: Any, **kwargs: Any):
        return _FakeStructuredOutput(self, schema)

    def _generate(
        self,
        messages: list[BaseMessage],
        stop: list[str] | None = None,
        run_manager: Any = None,
        **kwargs: Any,
    ) -> ChatResult:
        self.received_messages.append(list(messages))
        if not self.responses:
            raise AssertionError("FakeChatModel has no scripted response remaining.")
        response = self.responses.pop(0)
        if isinstance(response, str):
            message = AIMessage(content=response)
        elif isinstance(response, dict) and "tool" in response:
            message = AIMessage(
                content="",
                tool_calls=[
                    {
                        "name": response["tool"],
                        "args": response.get("args", {}),
                        "id": response.get("id", f"fake-call-{len(self.received_messages)}"),
                        "type": "tool_call",
                    }
                ],
            )
        else:
            raise TypeError("Scripted fake responses must be text or tool-call dictionaries.")
        return ChatResult(generations=[ChatGeneration(message=message)])
