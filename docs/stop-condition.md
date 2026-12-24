# Stop condition
Stop when the model replies with no tool call and its text passes the done check (done), or after max_steps (cap). Nothing else ends the run.

1. The cap is not optional. A model that keeps asking for tools is stopped only by the cap.
2. A done check needs an honest exit.
3. A tool call is not an answer. Every call gets its result, all in one message.