import random

import pytest

from minidb.database import Database
from minidb.node_format import MAX_VALUE_SIZE


def test_empty_database_reopens(tmp_path):
    path = tmp_path / "test.db"
    Database(path).close()
    with Database(path) as db:
        assert len(db) == 0
        assert db.get(1) is None


def test_data_survives_reopen(tmp_path):
    path = tmp_path / "test.db"
    rng = random.Random(0)
    reference = {}
    with Database(path) as db:
        for _ in range(3000):
            k = rng.randint(-5000, 5000)
            v = rng.randbytes(rng.randint(0, MAX_VALUE_SIZE))
            db.insert(k, v)
            reference[k] = v

    with Database(path) as db:
        db._tree.check_invariants()
        assert len(db) == len(reference)
        for k, v in reference.items():
            assert db.get(k) == v
        expected = sorted((k, v) for k, v in reference.items() if -100 <= k < 250)
        assert list(db.range(-100, 250)) == expected  # vaatii toimivat next-linkit


def test_insert_after_reopen(tmp_path):
    path = tmp_path / "test.db"
    with Database(path) as db:
        for k in range(500):
            db.insert(k, b"first")
    with Database(path) as db:
        for k in range(500, 1000):
            db.insert(k, b"second")
        db.insert(0, b"updated")
    with Database(path) as db:
        assert len(db) == 1000
        assert db.get(0) == b"updated"
        assert db.get(499) == b"first"
        assert db.get(999) == b"second"


def test_file_size_is_whole_pages(tmp_path):
    path = tmp_path / "test.db"
    with Database(path) as db:
        for k in range(1000):
            db.insert(k, b"v")
    assert path.stat().st_size % 4096 == 0


def test_rejects_too_long_value(tmp_path):
    with Database(tmp_path / "test.db") as db:
        with pytest.raises(ValueError):
            db.insert(1, b"x" * (MAX_VALUE_SIZE + 1))
