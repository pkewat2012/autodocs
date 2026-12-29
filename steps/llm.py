"""The model interface: every model call goes through ModelClient, so providers can be swapped."""


from dataclasses import dataclass, field
from typing import Any, Protocol

from google import genai
from google.genai import errors, types

from pydantic import BaseModel

from config import (
    API_KEY, MAX_OUTPUT_TOKENS, MAX_RATE_LIMIT_WAIT_S, MODEL_NAME, PRICES_USD_PER_MILLION,
    REQUEST_TIMEOUT_S, RETRY_ATTEMPTS, RETRY_STATUS_CODES,
)
import time
import httpx2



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

class ModelError(Exception):
    """The model call failed in a way the agent cannot fix."""

class BadRequest(ModelError): """400: our request is wrong."""
class AuthError(ModelError): """401/403: bad key."""
class QuotaExceeded(ModelError): """429 that will not reset soon."""
class ModelUnavailable(ModelError): """5xx after the retries."""
class ModelTimeout(ModelError): """No answer in time."""

class RateLimited(ModelError):
    """429 that resets soon."""
    retry_after: float = 0


def classify_429(exc: errors.ClientError) -> ModelError:
    details = (exc.details or {}).get("error", {}).get("details", [])
    delay_s, per_day = None, False
    for item in details:
        if item.get("@type", "").endswith("RetryInfo"):
            delay_s = float(item.get("retryDelay", "0s").rstrip("s") or 0)
        for violation in item.get("violations", []):
            per_day = per_day or "PerDay" in violation.get("quotaId", "")
    if per_day or delay_s is None or delay_s > MAX_RATE_LIMIT_WAIT_S:
        return QuotaExceeded(f"429, quota used up: {exc.message}")
    error = RateLimited(f"429, rate limit: retry in {delay_s:.0f} s")
    error.retry_after = delay_s
    return error

class GeminiClient:
    """ModelClient for Google's Gemini API."""

    def __init__(self, api_key: str, model: str):
        if model not in PRICES_USD_PER_MILLION:
            raise ValueError(f"no price recorded for {model}")
        self.model = model
        retry = types.HttpRetryOptions(
            attempts=RETRY_ATTEMPTS, initial_delay=2.0, max_delay=20.0,
            http_status_codes=RETRY_STATUS_CODES,
        )
        self.client = genai.Client(
            api_key=api_key,
            http_options=types.HttpOptions(timeout=REQUEST_TIMEOUT_S * 1000, retry_options=retry),
        )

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
            config.max_output_tokens = MAX_OUTPUT_TOKENS
        contents = self.to_contents(history)
        for attempt in range(3):
            try:
                response = self.client.models.generate_content(
                    model=self.model, contents=contents, config=config
                )
                break
            except errors.ClientError as exc:
                if exc.code == 429:
                    error = classify_429(exc)
                    if isinstance(error, RateLimited) and attempt < 2:
                        time.sleep(error.retry_after)
                        continue
                    raise error from exc
                if exc.code in (401, 403):
                    raise AuthError(f"key refused: {exc.message}") from exc
                raise BadRequest(f"request rejected: {exc.message}") from exc
            except errors.ServerError as exc:
                raise ModelUnavailable(f"server error ({exc.code}): {exc.message}") from exc
            except httpx2.TimeoutException as exc:
                raise ModelTimeout("no answer in time") from exc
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