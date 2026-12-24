# Stop condition
Stop when an ANSWER passes the done check (done), or after max_steps (cap). Nothing else ends the run.

1. The cap is not optional. Every step re-sends the whole history, so cost keeps growing.
2. A done check needs an honest exit, or the agent may invent an answer.