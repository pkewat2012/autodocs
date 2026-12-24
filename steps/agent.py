"""The agent loop, written by hand: think, act, run the tools, look at the results, repeat."""

import argparse
import sys
from collections.abc import Callable

from llm import API_KEY, MODEL_NAME, GeminiClient, Message, ModelClient, Usage, cost_usd
from practice_tools import count_lines, list_directory
from tools import Tool, run_tool

SYSTEM_PROMPT = """You answer questions about files by calling the tools you are given.
Never guess what a tool could tell you. Ask for several tools at once when they do not
depend on each other. When you have everything you need, reply with your answer and no
tool call."""


def answer_given(text: str) -> bool:
    """Default done check: any non-empty answer counts."""
    return bool(text.strip())


def run_loop(
    client: ModelClient,
    goal: str,
    tools: list[Tool],
    is_done: Callable[[str], bool] = answer_given,
    max_steps: int = 8,
    log: Callable[[str], None] = print,
):
    """Loop until an answer passes is_done or the step cap; return (answer, reason, usage)."""
    history = [Message(role="user", text=goal)]
    tools_by_name = {tool.name: tool for tool in tools}
    total = Usage()

    for step in range(1, max_steps + 1):
        reply = client.reply(SYSTEM_PROMPT, history, tools)
        total.add(reply.usage)
        history.append(reply.message)

        asked = ", ".join(f"{c.name}({c.args})" for c in reply.tool_calls)
        log(
            f"step {step:2d} · {reply.usage.input_tokens:>6,} in · "
            f"${cost_usd(client.model, total):.5f} so far · "
            f"{asked or reply.text.strip()[:70]}"
        )

        if reply.tool_calls:
            results = [
                {"id": c.id, "name": c.name, "result": run_tool(tools_by_name, c.name, c.args)}
                for c in reply.tool_calls
            ]
            history.append(Message(role="tool", tool_results=results))
            continue

        if is_done(reply.text):
            return reply.text, f"done at step {step}", total

        history.append(
            Message(role="user", text="Not done: the answer does not meet the goal. Try again.")
        )

    return None, f"step cap of {max_steps} reached", total


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="agent.py")
    parser.add_argument("goal")
    parser.add_argument("--max-steps", type=int, default=8)
    args = parser.parse_args(argv)

    client = GeminiClient(API_KEY, MODEL_NAME)
    tools = [Tool.from_function(count_lines), Tool.from_function(list_directory)]
    answer, reason, total = run_loop(client, args.goal, tools, max_steps=args.max_steps)

    print(
        f"\n{reason} · {total.input_tokens:,} in / {total.output_tokens:,} out · "
        f"${cost_usd(client.model, total):.5f}"
    )
    if answer:
        print(answer)
    return 0 if answer else 1


if __name__ == "__main__":
    sys.exit(main())