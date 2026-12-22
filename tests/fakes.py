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
