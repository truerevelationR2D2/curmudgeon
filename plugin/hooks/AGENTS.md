## Hooks

Hooks run in a user's Claude Code session. Preserve fail-open or block behavior
as specified by each hook, avoid unnecessary work on unrelated tool calls, and
do not read or write outside the documented project or plugin state.

Support Python 3.9+ and the Windows, macOS, Linux, and WSL2 launch paths. Run
`python plugin/tests/run_tests.py` after hook changes.
