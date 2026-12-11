## Shipped plugin

This directory is the installable Claude Code plugin. Keep the plugin manifest,
skills, agents, hooks, and packaged references internally consistent. Avoid
adding runtime dependencies or network behavior without a user request and
clear documentation.

Validate with `claude plugin validate --strict plugin` and the repository test
suite. Review `CONTRIBUTING.md` for test and release requirements.
