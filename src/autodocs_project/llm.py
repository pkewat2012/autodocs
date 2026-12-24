"""The model interface: every model call goes through ModelClient, so providers can be swapped."""


from dataclasses import dataclass, field
from typing import Any, Protocol

from google import genai
from google.genai import types

from pydantic import BaseModel

from config import API_KEY, MODEL_NAME, PRICES_USD_PER_MILLION





@dataclass
class Usage:
    """Tokens used by one or more model calls."""

    input_tokens: int = 0
    output_tokens: int = 0

    def add(self, other: "Usage") -> None:
        self.input_tokens += other.input_tokens
        self.output_tokens += other.output_tokens


@dataclass
class ToolCall:
    """One tool the model asked us to run."""

    id: str | None
    name: str
    args: dict[str, Any]


@dataclass
class Message:
    """One entry in the conversation."""

    role: str  # "user", "model" or "tool"
    text: str = ""
    tool_calls: list[ToolCall] = field(default_factory=list)
    tool_results: list[dict] = field(default_factory=list)
    raw: Any = None  # Gemini's own copy of a model turn


@dataclass
class ModelReply:
    """What came back from one model call."""

    text: str
    tool_calls: list[ToolCall]
    usage: Usage
    message: Message


def cost_usd(model: str, usage: Usage) -> float:
    price = PRICES_USD_PER_MILLION[model]
    return (usage.input_tokens * price["input"] + usage.output_tokens * price["output"]) / 1e6


class ModelClient(Protocol):
    model: str

    def reply(
        self, system: str, history: list[Message], tools: list,
        output_schema: type[BaseModel] | None = None,
    ) -> ModelReply:
        ...

    def count_tokens(self, history: list[Message]) -> int:
        ...


class GeminiClient:
    """ModelClient for Google's Gemini API."""

    def __init__(self, api_key: str, model: str):
        if model not in PRICES_USD_PER_MILLION:
            raise ValueError(f"no price recorded for {model}")
        self.model = model
        self.client = genai.Client(api_key=api_key)

    def to_contents(self, history: list[Message]) -> list[types.Content]:
        contents = []
        for message in history:
            if message.role == "model":
                contents.append(message.raw)
            elif message.role == "tool":
                # All results of one turn go back together, each with its call's id.
                parts = [
                    types.Part(
                        function_response=types.FunctionResponse(
                            id=r["id"], name=r["name"], response=r["result"]
                        )
                    )
                    for r in message.tool_results
                ]
                contents.append(types.Content(role="user", parts=parts))
            else:
                contents.append(types.Content(role="user", parts=[types.Part(text=message.text)]))
        return contents

    def to_tools(self, tools: list) -> list[types.Tool]:
        if not tools:
            return []
        declarations = [
            types.FunctionDeclaration(
                name=tool.name,
                description=tool.description,
                parameters_json_schema=tool.args_model.model_json_schema(),
            )
            for tool in tools
        ]
        return [types.Tool(function_declarations=declarations)]

    def reply(
        self, system: str, history: list[Message], tools: list,
        output_schema: type[BaseModel] | None = None,
    ) -> ModelReply:
        config = types.GenerateContentConfig(
            system_instruction=system,
            tools=self.to_tools(tools),
            # Our loop runs the tools, not the SDK.
            automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=True),
        )
        if output_schema is not None:
            config.response_mime_type = "application/json"
            config.response_schema = output_schema
        response = self.client.models.generate_content(
            model=self.model, contents=self.to_contents(history), config=config
        )
        content = response.candidates[0].content
        parts = content.parts or []
        calls = [
            ToolCall(p.function_call.id, p.function_call.name, dict(p.function_call.args or {}))
            for p in parts
            if p.function_call
        ]
        text = "".join(p.text for p in parts if p.text and not p.thought)
        meta = response.usage_metadata
        usage = Usage(
            meta.prompt_token_count or 0,
            (meta.candidates_token_count or 0) + (meta.thoughts_token_count or 0),
        )
        message = Message(role="model", text=text, tool_calls=calls, raw=content)
        return ModelReply(text, calls, usage, message)

    def count_tokens(self, history: list[Message]) -> int:
        return self.client.models.count_tokens(
            model=self.model, contents=self.to_contents(history)
        ).total_tokens