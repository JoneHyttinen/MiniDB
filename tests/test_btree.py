"""B+-puun testit. Nämä epäonnistuvat, kunnes vaihe 2 on toteutettu."""

import random

import pytest

from minidb import BPlusTree
from minidb.btree import InternalNode


def test_empty_tree_returns_none():
    tree = BPlusTree()
    assert tree.get(1) is None


def test_insert_and_get_single():
    tree = BPlusTree()
    tree.insert(42, b"hello")
    assert tree.get(42) == b"hello"
    assert tree.get(43) is None


def test_insert_overwrites_existing_key():
    tree = BPlusTree()
    tree.insert(1, b"a")
    tree.insert(1, b"b")
    assert tree.get(1) == b"b"
    assert len(tree) == 1


@pytest.mark.parametrize("order", [3, 4, 5, 32])
@pytest.mark.parametrize("pattern", ["ascending", "descending", "random"])
def test_many_inserts_cause_splits(order, pattern):
    keys = list(range(500))
    if pattern == "descending":
        keys.reverse()
    elif pattern == "random":
        random.Random(order).shuffle(keys)

    tree = BPlusTree(order=order)
    for k in keys:
        tree.insert(k, str(k).encode())
        tree.check_invariants()

    for k in keys:
        assert tree.get(k) == str(k).encode()
    assert isinstance(tree.root, InternalNode)  # puu on kasvanut korkeutta
    assert len(tree) == 500


def test_range_scan():
    tree = BPlusTree(order=4)
    for k in range(0, 100, 2):
        tree.insert(k, str(k).encode())
    result = [k for k, _ in tree.range(10, 21)]
    assert result == [10, 12, 14, 16, 18, 20]
    assert list(tree.range(200, 300)) == []


@pytest.mark.parametrize("seed", range(5))
def test_matches_dict_reference(seed):
    """Satunnaistesti: puun pitää käyttäytyä kuin dict."""
    rng = random.Random(seed)
    tree = BPlusTree(order=rng.choice([3, 4, 7]))
    reference: dict[int, bytes] = {}

    for _ in range(2000):
        k = rng.randint(-1000, 1000)
        v = rng.randbytes(rng.randint(0, 20))
        tree.insert(k, v)
        reference[k] = v

    tree.check_invariants()
    for k in range(-1100, 1100):
        assert tree.get(k) == reference.get(k)

    lo, hi = sorted(rng.sample(range(-1000, 1000), 2))
    expected = sorted((k, v) for k, v in reference.items() if lo <= k < hi)
    assert list(tree.range(lo, hi)) == expected
