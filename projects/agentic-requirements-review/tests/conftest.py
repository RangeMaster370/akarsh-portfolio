import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))


@pytest.fixture(scope="session")
def system():
    from arr.system import build
    return build(dsn="")   # exact in-memory store, so tests run without PostgreSQL
