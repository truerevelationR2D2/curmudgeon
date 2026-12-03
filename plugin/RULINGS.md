# Design rulings referenced in the code

Comments in Curmudgeon's scripts and hooks cite the maintainer's design rulings as `§2` or `§5.NN` (sometimes
`03 §5.NN`, after the file they are kept in). This is the public index of every ruling the plugin's code, its tests and the eval kit cite: what
was decided, and when. The design invariants (`§2`) are the evidence rules the README describes under "How a review runs".

| Ruling | Date | What was decided |
|---|---|---|
| §2 invariant 3 | from the start | A quote that isn't at its cited line retracts the finding. |
| §2 invariant 4 | from the start | Surviving findings are re-checked by a blind verifier whose default is "not a defect"; a verifier may lower an impact, never raise it; a refutation must cite a real guard as `file:line`. Which findings each tier verifies is stated exactly (§5.56). |
| §5.6 | 20 Oct 2026 | Proportionality: Curmudgeon sizes each job (a document doesn't get the sweep a large code change needs). |
| §5.8 | 20 Oct 2026 | Measure against the competition: the benchmark runs task by task against the alternatives, in an apples-to-apples death match. |
| §5.13 | 20 Oct 2026 | The step-by-step browser driver: security first; anything that loosens a security default asks the user, with a one-line reason. |
| §5.15 | 20 Oct 2026 | Never give up silently: an agent stuck on one thing gets a "rope" (change approach or declare it can't verify), then is moved on, and the stuck record is kept. |
| §5.20 | 23 Oct 2026 | The death match covers the specialist tools too (Semgrep and others that do one part of the job), not only Anthropic's own. |
| §5.22 | 24 Oct 2026 | The death match is a development benchmark of capability, parity and quality, not a feature of the plugin. |
| §5.29 | 24 Oct 2026 | Reviewer blindness is structural: each reviewer and verifier works in a private frozen copy of the project, and a guard keeps it there. |
| §5.37 | 24 Oct 2026 | Optimising never costs quality: every cost saving is measured against the baseline and kept only if recall, precision, impact misses, decoy hits and clean-twin results are no worse. |
| §5.38 | 24 Oct 2026 | The 5.1 plan (lead diet as a lab experiment, lite measured against full, batched verifiers, stricter Lows with Nits below them, fastest results first, the security scan as its own release). |
| §5.40 | 26 Oct 2026 | The security feed is a local database the user places and signs off on: nothing about the project leaves the machine, the user picks the folder and approves the size and schedule. |
| §5.45 | 27 Oct 2026 | Cost experiments ship first as a separate packaged branch, and are dropped if quality falls. |
| §5.46 | 28 Oct 2026 | 5.2.1: the cost-saving changes go into the lite tier only; the full tier is left as it was. |
| §5.47 | 28 Oct 2026 | The 5.2.1 builds were merged into one, after their measurements. |
| §5.53 | 29 Oct 2026 | The 5.2.4 benchmark: a stronger repeat of the death match against Anthropic's review options, under documented conditions, with planted-bug detection kept separate from other findings, blind labelling, and the code-review plugin's agent-launch failure reported explicitly. |
| §5.56 | 29 Oct 2026 | Fixes from an independent combined review, approved item by item: the scan's FAILs reach the counts; a strict quote check (the cited line or one either side, case kept, at least 12 characters); split impacts filed at the highest and verified; one reviewer's findings never merged; self-reported runs capped below "confirmed"; one rule for what each tier verifies, with DEGRADED when a required verdict is missing; verifier verdicts saved by a hook; the teardown checked against the counts; a repository's own rules and scope files used only once approved; reviewer copies without git history; no writes through links, no installs, no network from reviewer copies; consent recorded per run for live sites and writes; verifiers limited to one batch of packets, read by path; rulings that hide only their exact finding; a record that each reviewer worked in its private copy; CI on Windows and macOS, with Python 3.14. |
| §5.57 | 30 Oct 2026 | Fixes from the full audit of 5.2.5, approved in five batches: a ledger Curmudgeon didn't write on this machine is set aside, never trusted; a verifier lowers a finding to Nit only from Low, and a downgrade of two or more steps, or from Critical or High, needs a run or trace and a cited file:line; a Critical, High or Medium raised by one reviewer goes to a blind verifier, and a single-vote Medium is kept only if confirmed; git runs without the project's own .git/config commands; the page server answers a refused request with 404 itself, never by serving a file; the review file names a finding's source; `--online` needs the owner's consent for the run; links out of the project are never read; every Critical gets its own verifier and the full tier walks the variant hunt. |
| §5.57.8 | 2 Nov 2026 | Taking a Critical or a High below High needs a refutation's evidence: an executed run for a Critical, and the attacker, the gain and a listed reason for a security finding (Qodo's review of PR #14). |
| §5.57 item 61 | 24 Nov 2026 | When several reviewers ran, a Low only one of them raised, with a quote that checked out, goes to one blind verifier and is kept only if it confirms (as a single-vote Medium, §5.57.6), instead of being dropped unchecked; and a reviewer is asked once, at its stop, to split a finding whose title joins two clauses if its parts need different fixes. |
| §5.57 item 67 | 30 Nov 2026 | Fix first, one full review at the end: the planned permanent fixes (a proctor mark is never lost silently, one command runs every free check, the eval records the models a run used) are built with failing-first tests and reviewed together with 5.10.3 at the end. |
| §5.57 item 70 | 2 Dec 2026 | 5.10.4: the tally asks for a dedup pass only before one has run, a verifier's blocked command is listed for the owner as a reviewer's is, and each run starts with an empty stops folder (the last run's records are kept in its history). |

`§11` in `security_feed.py` is section 11 of the Semantic Versioning 2.0.0 specification, not a ruling.
