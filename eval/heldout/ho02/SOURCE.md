# ho02: dateutil/dateutil

- **Upstream:** https://github.com/dateutil/dateutil
- **Fix commit:** https://github.com/dateutil/dateutil/commit/d23ff760f8448b51579016d96f39590018445724 (2026-11-01)
- **Commit title:** Fix yearday=366 resolving to Dec 30 in leap years
- **Licence:** Apache-2.0 and BSD-3-Clause (the file states both), from `LICENSE` at that commit, copied verbatim as `LICENSE.upstream`.
- **`bug/relativedelta.py`:** `src/dateutil/relativedelta.py` at the fix commit's parent, unchanged.
- **`clean/relativedelta.py`:** the same file at the fix commit, unchanged (the clean control).
- **`fix.diff`:** the commit's change to that file.
- **Keys:** `key.json` keys the function (or class) that holds the bug; `key-line.json` is the narrower line key the 8 Dec pilot was scored with, written before that run. `key.json` was written after the pilot, so on this case only the line key is a before-the-run key.

Third-party code, reviewed as evidence only. Not part of Curmudgeon and not covered by its MIT licence.
