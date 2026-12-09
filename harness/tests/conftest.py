from pathlib import Path

import pytest

from pst import provenance


_CHECKOUT = Path(__file__).resolve().parents[1]


@pytest.fixture(autouse=True)
def isolate_checkout_provenance(monkeypatch):
    """Skip the real checkout diff when building temporary test runs."""
    original_git_diff = provenance.git_diff

    def git_diff(root=None):
        source_root = provenance.PROJECT_ROOT if root is None else Path(root)
        if source_root.resolve() == _CHECKOUT:
            return ""
        return original_git_diff(root)

    monkeypatch.setattr(provenance, "git_diff", git_diff)
