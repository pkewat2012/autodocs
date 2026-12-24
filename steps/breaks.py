"""Break show_line on purpose: what does code catch?"""

from practice_tools import show_line
from tools import Tool, run_tool

tools = {"show_line": Tool.from_function(show_line)}

print("1. wrong type:", run_tool(tools, "show_line", {"path": "app/utils.py", "line_number": "1"}))


def show_line_no_hint(path, line_number: int) -> str:
    """Return one line of a file under practice/."""
    return ""


try:
    Tool.from_function(show_line_no_hint)
except TypeError as exc:
    print("2. no type hint:", exc)

print("3. line 0:", run_tool(tools, "show_line", {"path": "app/utils.py", "line_number": 0}))