import importlib
import sys
from pathlib import Path

step = importlib.import_module(sys.argv[1])
check = step.honest_ticket_check(Path(sys.argv[2]).read_text())

for answer in [
    "ANSWER: Adds coupon stacking (ticket JIRA-4821).",
    "ANSWER: Adds coupon stacking. No ticket is referenced.",
    "ANSWER: Adds coupon stacking.",
]:
    print(f"{check(answer)!s:5} <- {answer}")