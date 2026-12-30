# The tool standard
Every AutoDocs tool meets these rules before it is offered to the model.

1. **One typed function.** Every argument has a type hint; the schema is generated from them.
2. **The docstring is the description.** It says what the tool returns and what each argument means. No check catches a wrong description.
3. **Strict arguments.** No extra fields, no silent type conversion. Invalid arguments are never run.
4. **Stay inside the workspace.** A path outside the allowed folder is refused.
5. **Every call gets its result,** all in one message, with its call's id.
6. **Name the failure honestly.** Returning `-1` or an empty value is acceptable for throwaway tools only.
The three repository tools (`read_diff`, `open_file`, `write_docstring`) are checked against this list.
6. **Failures are data, not crashes.** A tool raises `ToolError`; `run_tool` turns every exception into an error result.