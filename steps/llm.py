"""The model interface: a ModelClient shape with a Gemini adapter."""

import os
from dataclasses import dataclass
from typing import Protocol

from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()

API_KEY = os.environ["GEMINI_API_KEY"]
MODEL_NAME = "gemini-3.5-flash-lite"

# Dollars per 1M tokens. Output includes thinking tokens.
PRICES_USD_PER_MILLION = {
    "gemini-3.5-flash-lite": {"input": 0.30, "output": 2.50},
    "gemini-3.6-flash": {"input": 0.75, "output": 3.75},
}


@dataclass
class Usage:
    """Tokens used by one or more model calls."""

    input_tokens: int = 0
    output_tokens: int = 0

    def add(self, other: "Usage") -> None:
        """Add another call's tokens to this total."""
        self.input_tokens += other.input_tokens
        self.output_tokens += other.output_tokens


@dataclass
class ModelReply:
    """The model's text and what the call cost in tokens."""

    text: str
    usage: Usage


def cost_usd(model: str, usage: Usage) -> float:
    """Cost of the usage at the published rates."""
    price = PRICES_USD_PER_MILLION[model]
    return (
        usage.input_tokens * price["input"]
        + usage.output_tokens * price["output"]
    ) / 1e6


class ModelClient(Protocol):
    """Anything that can answer a conversation."""

    model: str

    def reply(self, system: str, messages: list[dict]) -> ModelReply: ...

    def count_tokens(self, messages: list[dict]) -> int: ...


class GeminiClient:
    """ModelClient for Google's Gemini API."""

    def __init__(self, api_key: str, model: str):
        if model not in PRICES_USD_PER_MILLION:
            raise ValueError(f"no price recorded for {model}")
        self.model = model
        self.client = genai.Client(api_key=api_key)

    def to_contents(self, messages: list[dict]) -> list[types.Content]:
        """Turn plain dict messages into Gemini Content objects."""
        return [
            types.Content(role=m["role"], parts=[types.Part(text=m["text"])])
            for m in messages
        ]

    def reply(self, system: str, messages: list[dict]) -> ModelReply:
        """Send the conversation and return the model's next turn."""
        response = self.client.models.generate_content(
            model=self.model,
            contents=self.to_contents(messages),
            config=types.GenerateContentConfig(system_instruction=system),
        )
        meta = response.usage_metadata
        output = (meta.candidates_token_count or 0) + (
            meta.thoughts_token_count or 0
        )
        return ModelReply(
            response.text or "",
            Usage(meta.prompt_token_count or 0, output),
        )

    def count_tokens(self, messages: list[dict]) -> int:
        """Count input tokens (the system prompt isn't counted)."""
        return self.client.models.count_tokens(
            model=self.model, contents=self.to_contents(messages)
        ).total_tokens


if __name__ == "__main__":
    client: ModelClient = GeminiClient(API_KEY, MODEL_NAME)
    system = "Answer in at most ten words."
    messages = [{"role": "user", "text": "What is a pull request?"}]
    total = Usage()

    for follow_up in ["Who usually reviews it?", None]:
        print("Counted:", client.count_tokens(messages))
        answer = client.reply(system, messages)
        print("Gemini:", answer.text)
        total.add(answer.usage)
        messages.append({"role": "model", "text": answer.text})
        if follow_up:
            messages.append({"role": "user", "text": follow_up})

    print("Total usage:", total)
    print(f"Total cost: ${cost_usd(client.model, total):.6f}")