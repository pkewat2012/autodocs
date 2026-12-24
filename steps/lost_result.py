"""A lost result: one of the model's calls never gets its answer back."""

from agent import run_loop
from llm import API_KEY, MODEL_NAME, GeminiClient
from practice_tools import count_lines, list_directory
from tools import Tool


class DroppingClient(GeminiClient):
    """Loses all but the first result of every batch."""

    def to_contents(self, history):
        contents = super().to_contents(history)
        for content in contents:
            if content.role == "user" and content.parts and content.parts[0].function_response:
                content.parts = content.parts[:1]
        return contents


tools = [Tool.from_function(count_lines), Tool.from_function(list_directory)]
for label, cls in [("both results sent", GeminiClient), ("one result lost", DroppingClient)]:
    print(f"== {label}")
    answer, reason, total = run_loop(
        cls(API_KEY, MODEL_NAME), "How many lines do app/main.py and app/utils.py each have?", tools
    )
    print(reason, "\n", answer)