---
name: run-tests-python
description: Run targeted Nox tests across supported Python and dependency versions.
---

# Run Python Tests

- Delegate targeted tests and related fixes to a subagent when available.

- Run commands from the repository root.

- Use Nox to run affected tests across every configured Python version and the lowest/highest dependency versions:

    ```bash
    bash .agents/run_validation.sh . uv run nox -s tests tests_lowest_deps tests_highest_deps -- tests/<package>_tests/test_<module>.py
    ```

- Narrow further with `::test_<name>` or `-k <expression>` when useful. Avoid direct pytest runs that skip the
    compatibility matrix.

- Successful logs are deleted automatically. On failure, inspect relevant excerpts from the reported `.agents/.tmp/` log
    and delete it once done.

- For completion-hook changes, target `tests/test_run_precommit.py` with the same Nox sessions. .

- Return commands, pass/fail counts, brief fixes, and unresolved blockers. Do not claim untested Python or dependency
    versions passed.
