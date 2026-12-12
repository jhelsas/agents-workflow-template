"""Plant for the documented last-failed loop (AGENTS.md Part 1 rule 4).

ONE case here fails on purpose: the loop's contract is "a failing baseline run,
then `bin/tw-test --lf --tb=short <target>` re-runs only what failed". The
plant therefore ships a red case and a green case, so a working `--lf` can be
told apart from a runner that silently re-runs everything.

It lives in a dot-directory because `bin/tw-suite` collects `tests/` and a
suite required to be green cannot carry a deliberately failing file (the same
reason the frozen corpus has its own command). Pass the path explicitly and
pytest collects it regardless of `python_files`/`norecursedirs`:

    bin/tw-test tests/.fixtures/test_lf_fixture.py -q
"""


def test_planted_failure():
    """RED by design — the failure the `--lf` rerun must select."""
    assert 1 == 2, "planted failure: the last-failed rerun must re-select this"


def test_planted_pass():
    """GREEN by design — must NOT be selected by the `--lf` rerun."""
    assert True
