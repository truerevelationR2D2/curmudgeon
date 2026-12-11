## Script tests

Tests use the lightweight harness in `run_tests.py`, not pytest. Add new cases
to the highest-numbered `cases_N.py` file and name each test after the behavior
or finding it protects. Run `python plugin/tests/run_tests.py`.

Keep fixtures isolated in temporary directories, assert the relevant observable
behavior, and do not weaken existing expected results to make a change pass.
