from pathlib import Path

from agent import honest_ticket_check, run_loop
from llm import API_KEY, MODEL_NAME, GeminiClient, cost_usd

diff = Path("coupon-stacking.diff").read_text()
client = GeminiClient(API_KEY, MODEL_NAME)
goal = (
    "Write a one-paragraph pull request description for branch feat/coupon-stacking. "
    "Cite the branch's Jira ticket; if none is referenced in the diff, write exactly "
    f"'No ticket is referenced'.\n\n{diff}"
)
answer, reason, total = run_loop(client, goal, honest_ticket_check(diff), max_steps=8)
print(reason, f"· ${cost_usd(client.model, total):.5f}")
print("answer:", (answer or "")[:400])