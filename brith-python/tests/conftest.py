import io
from pathlib import Path

import pytest

FIXTURES = Path(__file__).parent / "fixtures"


@pytest.fixture
def fixtures():
    return FIXTURES


def run_cli(main, argv, **kw):
    out = io.StringIO()
    assert main(argv, stdout=out, **kw) == 0
    return out.getvalue()
