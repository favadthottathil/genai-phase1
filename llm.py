import asyncio
from collections.abc import AsyncIterator
from typing import Protocol
import json

class LLM(Protocol):
    def stream(self, prompt:str) -> AsyncIterator[str]: ...
    async def complete(self, messages: list[dict]) -> str: ...


class FakeLLM:
    """Stands in for a real model: yields words with a small delay."""

    def __init__(self, delay: float = 0.2):
        self.delay = delay

    async def stream(self, prompt: str) -> AsyncIterator[str]:
        for word in f"Fake answer to: {prompt}".split():
            yield word + " "
            await asyncio.sleep(self.delay)

    async def complete(self, messages: list[dict]) -> str:
        last = messages[-1]["content"]
        return json.dumps({"title": last[:20], "tags": ["fake", "demo"], "score": 0.9})


def get_llm() -> LLM:
    return FakeLLM()                