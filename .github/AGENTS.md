## GitHub configuration

Keep workflows least-privileged, offline where practical, and free of project
secrets. Pin third-party actions to full commit SHAs and disable persisted
checkout credentials unless a job needs them.

Run the relevant local validation before changing CI. Preserve the Python
version and operating-system coverage documented in `CONTRIBUTING.md`.
