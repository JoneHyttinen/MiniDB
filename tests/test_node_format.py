import random

import pytest

from minidb.node_format import (
    INTERNAL,
    INTERNAL_MAX_KEYS,
    LEAF,
    LEAF_MAX_KEYS,
    MAX_VALUE_SIZE,
    decode_internal,
    decode_leaf,
    encode_internal,
    encode_leaf,
    node_type,
)
from minidb.pager import PAGE_SIZE


def test_capacities():
    assert LEAF_MAX_KEYS == 15
    assert INTERNAL_MAX_KEYS == 340


def test_leaf_roundtrip():
    keys = [-5, 0, 3, 2**62]
    values = [b"", b"a", b"\x00\x01\x02", b"x" * MAX_VALUE_SIZE]
    page = encode_leaf(keys, values, next_leaf=42)
    assert len(page) == PAGE_SIZE
    assert node_type(page) == LEAF
    assert decode_leaf(page) == (keys, values, 42)


def test_full_leaf_roundtrip():
    rng = random.Random(1)
    keys = sorted(rng.sample(range(-(10**9), 10**9), LEAF_MAX_KEYS))
    values = [rng.randbytes(rng.randint(0, MAX_VALUE_SIZE)) for _ in keys]
    assert decode_leaf(encode_leaf(keys, values, 0)) == (keys, values, 0)


def test_empty_leaf_roundtrip():
    assert decode_leaf(encode_leaf([], [], 0)) == ([], [], 0)


def test_internal_roundtrip():
    keys = list(range(0, INTERNAL_MAX_KEYS * 10, 10))
    children = list(range(1, INTERNAL_MAX_KEYS + 2))
    page = encode_internal(keys, children)
    assert len(page) == PAGE_SIZE
    assert node_type(page) == INTERNAL
    assert decode_internal(page) == (keys, children)


def test_rejects_overfull_and_invalid():
    with pytest.raises(ValueError):
        encode_leaf(list(range(LEAF_MAX_KEYS + 1)), [b""] * (LEAF_MAX_KEYS + 1), 0)
    with pytest.raises(ValueError):
        encode_leaf([1], [b"x" * (MAX_VALUE_SIZE + 1)], 0)
    with pytest.raises(ValueError):
        encode_internal([1, 2], [10, 11])  # lapsia pitää olla avaimia yksi enemmän
