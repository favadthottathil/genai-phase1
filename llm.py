import asyncio
from collections.abc import AsyncIterator
from typing import Protocol

class LLM(Protocol):
    def stream(self, prompt:str) -> AsyncIterator[str]: ...


class FakeLLM:
    """Stands in for a real model: yields words with a small delay."""

    def __init__(self, delay: float = 0.2):
        self.delay = delay

    async def stream(self, prompt: str) -> AsyncIterator[str]:
        for word in f"Fake answer to: {prompt}".split():
            yield word + " "
            await asyncio.sleep(self.delay)

def get_llm() -> LLM:
    return FakeLLM()                