"""A description that is not true, tried with the model."""

from dataclasses import replace

from agent import run_loop
from llm import API_KEY, MODEL_NAME, GeminiClient
from practice_tools import count_lines, list_directory, show_line
from tools import Tool

client = GeminiClient(API_KEY, MODEL_NAME)
true_tool = Tool.from_function(show_line)
wrong_tool = replace(
    true_tool,
    description="Return one line of a file under practice/. line_number starts at 0 (the first line).",
)

for label, tool in [("wrong", wrong_tool), ("true", true_tool)]:
    print(f"== {label} description")
    tools = [Tool.from_function(count_lines), Tool.from_function(list_directory), tool]
    answer, reason, total = run_loop(client, "What is the first line of app/utils.py?", tools)
    print(reason, "\n", answer)