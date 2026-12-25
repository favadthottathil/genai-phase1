import asyncio
from collections.abc import AsyncIterator
from typing import Protocol
import json
from pydantic import BaseModel, ValidationError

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

async def complete_json(llm: LLM, messages: list[dict], schema: type[BaseModel], max_attempt: int = 3):
    messages = list(messages)
    for attempt in range(max_attempt):
        raw = await llm.complete(messages)
        try:
            return schema.model_validate_json(raw)
        except ValidationError as exc:
            if attempt == max_attempt - 1:
                raise
            messages.append({"role": "assistant", "content": raw})
            messages.append({"role": "user", "content": f"invalid: {exc}. Replay with ONLY corrected JSON."})          
    raise RuntimeError("unreachable")                 