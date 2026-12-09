"""Known stale tests in the harness as copied from the research working tree (2026-11-30).

The harness here is a byte-for-byte copy of the working tree that produced the recorded data, so its
code is left untouched. Three of its own tests were stale in that working tree. They are marked as
expected failures (strict: if one starts passing, the suite says so) instead of being edited or hidden.
None of them touches recorded data: two concern the offline fake client used for dry runs, one patches
a function under a name that the working tree had renamed. See KNOWN_ISSUES.md, issue H-01.
"""
import pytest

STALE = {
    "tests/test_openrouter.py::test_the_fake_encoder_uses_only_the_words_of_the_game_named_in_the_prompt[gen-z-v1]":
        "the dry-run fake encoder still draws from an older Gen-Z word list than games/gen-z-v1.json",
    "tests/test_openrouter.py::test_the_fake_encoder_uses_only_the_words_of_the_game_named_in_the_prompt[gen-z-v2]":
        "the dry-run fake encoder still draws from an older Gen-Z word list than games/gen-z-v2.json",
    "tests/test_run_pilot.py::test_a_fault_while_reading_a_reply_still_writes_the_row_and_then_stops_the_go":
        "the test patches pst.run.clean, which the working tree renamed to clean_for_game",
}


# Tests that replay a paid run from its own folder. The raw run folders (5.6 GB) stay in the private
# research archive, so these are skipped here; the other tests that need a run folder skip themselves.
NEEDS_RAW_RUNS = {
    "tests/test_run_dry.py::test_the_old_sampler_draws_the_same_games_as_before":
        "needs runs/smoke-models-20261116/ from the raw archive",
}


def pytest_collection_modifyitems(config, items):
    for item in items:
        reason = STALE.get(item.nodeid)
        if reason:
            item.add_marker(pytest.mark.xfail(reason=reason, strict=True))
        reason = NEEDS_RAW_RUNS.get(item.nodeid)
        if reason:
            item.add_marker(pytest.mark.skip(reason=reason))
