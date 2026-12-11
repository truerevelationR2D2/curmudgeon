## Continuous integration

The CI workflow runs the custom script tests, golden checks, replay checks, and
the accept/kill gate self-test across supported Python versions and platforms.
Keep workflow permissions minimal, action references SHA-pinned, and commands
consistent with repository scripts. Do not add model calls or credentials to
the free validation workflow.
