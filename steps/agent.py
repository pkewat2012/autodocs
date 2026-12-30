"""The agent loop, written by hand: it ends when the answer fits the contract."""
import time
from collections.abc import Callable
from dataclasses import dataclass, field

from pydantic import BaseModel, ValidationError

from llm import Message, ModelClient, ModelError, Usage, cost_usd
from tools import FailureInjector, Tool, run_tool

SYSTEM_PROMPT = """You are AutoDocs. You document a finished branch of a Python repository.
Work in this order: read the diff; open any file you need to understand code the diff uses
but does not show; fix docstrings that are missing or wrong with write_docstring; then answer.
Rules:
- `functions` lists every application function the diff adds OR modifies (any changed line
  inside it), not only new ones. Skip tests and migrations.
- Describe only behaviour you read in code. Never guess what an unread helper does.
- could_not_determine lists, one item each: helpers the diff calls that you did not open,
  functions with no body (`...` or `pass`), and files that do not parse.
- Copy names, paths and URLs exactly as they appear in the code.
- Ask for several tools at once when they do not depend on each other.
- A tool result marked "error" is information. Try another way once; if it fails again,
  record it in could_not_determine and carry on. Do not repeat a failing call.
- Watch the budget line below. When it is nearly spent, answer with what you have.
You are done when every changed function is in `functions` and every field is filled."""


@dataclass
class RunResult:
    """How a run ended, what it produced and what it cost."""

    writeup: BaseModel | None
    stop_reason: str
    steps: int
    usage: Usage
    cost_usd: float
    tool_calls: int = 0
    tool_errors: int = 0
    trace: list[str] = field(default_factory=list)


def short(value, limit: int = 80) -> str:
    text = str(value).replace("\n", " ")
    return text if len(text) <= limit else text[:limit] + "…"


@dataclass
class Limits:
    max_steps: int = 12
    budget_tokens: int = 60_000
    max_seconds: float = 300


def budget_line(usage: Usage, limits: Limits, step: int, failed_rounds: int) -> str:
    used = usage.input_tokens + usage.output_tokens
    line = (f"\n\nBudget: {used:,} of {limits.budget_tokens:,} tokens used; "
            f"step {step} of {limits.max_steps}.")
    if failed_rounds >= 2:
        line += (" Every recent tool call failed: stop calling tools and answer now,"
                 " listing what you could not do in could_not_determine.")
    return line


def run_agent(client: ModelClient, goal: str, tools: list[Tool],
              output_schema: type[BaseModel], limits: Limits | None = None,
              failures: FailureInjector | None = None,
              log: Callable[[str], None] = print) -> RunResult:
    """Run until it answers, or a step, token or time ceiling is reached."""
    limits = limits or Limits()
    failures = failures or FailureInjector()
    history = [Message(role="user", text=goal)]
    tools_by_name = {tool.name: tool for tool in tools}
    usage, trace, tool_calls, tool_errors = Usage(), [], 0, 0
    failed_rounds, started = 0, time.monotonic()

    def note(line: str) -> None:
        trace.append(line)
        log(line)

    def result(writeup, reason: str, step: int) -> RunResult:
        return RunResult(writeup, reason, step, usage, cost_usd(client.model, usage),
                         tool_calls, tool_errors, trace)

    for step in range(1, limits.max_steps + 1):
        if usage.input_tokens + usage.output_tokens >= limits.budget_tokens:
            return result(None, f"token budget of {limits.budget_tokens:,} spent", step - 1)
        if time.monotonic() - started >= limits.max_seconds:
            return result(None, f"time limit of {limits.max_seconds:.0f} s reached", step - 1)
        if failed_rounds >= 4:
            return result(None, "gave up: every tool call failed 4 rounds in a row", step - 1)
        try:
            system = SYSTEM_PROMPT + budget_line(usage, limits, step, failed_rounds)
            reply = client.reply(system, history, tools, output_schema)
        except ModelError as exc:
            note(f"step {step} · model call failed: {exc}")
            return result(None, f"model error: {type(exc).__name__}", step)
        usage.add(reply.usage)
        history.append(reply.message)
        tokens = f"{reply.usage.input_tokens:,} in / {reply.usage.output_tokens:,} out"

        if not reply.tool_calls:
            note(f"step {step} · final answer · {tokens}")
            try:
                return result(output_schema.model_validate_json(reply.text), "done", step)
            except ValidationError as exc:
                return result(None, f"answer did not match the schema: {short(exc, 200)}", step)

        results = []
        for call in reply.tool_calls:
            if failures.should_fail():
                outcome = {"error": f"{call.name} failed: injected failure"}
            else:
                outcome = run_tool(tools_by_name, call.name, call.args)
            tool_calls += 1
            tool_errors += "error" in outcome
            note(f"step {step} · {call.name}({short(call.args, 60)}) → {short(outcome, 70)}")
            results.append({"id": call.id, "name": call.name, "result": outcome})
        history.append(Message(role="tool", tool_results=results))
        failed_rounds = failed_rounds + 1 if all("error" in r["result"] for r in results) else 0
        note(f"step {step} · {len(results)} tool call(s) · {tokens}")

    return result(None, f"step cap of {limits.max_steps} reached", limits.max_steps)