"""Solmujen sarjallistaminen sivuiksi (vaihe 3).

Jokainen B+-puun solmu tallennetaan omalle sivulleen. Ensimmäinen tavu
kertoo solmun tyypin (LEAF tai INTERNAL).

Lehtisolmun sivu:
    LEAF_HEADER   tyyppi (1 B), avainten määrä (2 B), seuraavan lehden sivu (4 B, 0 = ei ole)
    LEAF_CELL * n avain (8 B), arvon pituus (1 B), arvo täytettynä 255 tavuun

Sisäsolmun sivu:
    INTERNAL_HEADER  tyyppi (1 B), avainten määrä (2 B)
    INTERNAL_CELL*n  lapsi_i (4 B), avain_i (8 B)
    CHILD            viimeinen lapsi (4 B)

Sisäsolmussa on aina yksi lapsi enemmän kuin avaimia.
Kaikki rakenteet ovat little-endian ("<"), joten niissä ei ole tasaustäytettä.
"""

from __future__ import annotations

import struct

from minidb.pager import PAGE_SIZE

LEAF = 1
INTERNAL = 2
MAX_VALUE_SIZE = 255

LEAF_HEADER = struct.Struct("<BHI")
LEAF_CELL = struct.Struct("<qB255s")
INTERNAL_HEADER = struct.Struct("<BH")
INTERNAL_CELL = struct.Struct("<Iq")
CHILD = struct.Struct("<I")

LEAF_MAX_KEYS = (PAGE_SIZE - LEAF_HEADER.size) // LEAF_CELL.size  # 15
INTERNAL_MAX_KEYS = (PAGE_SIZE - INTERNAL_HEADER.size - CHILD.size) // INTERNAL_CELL.size  # 340


def node_type(page: bytes | bytearray) -> int:
    """Palauttaa sivun solmutyypin (LEAF tai INTERNAL)."""
    return page[0]


def encode_leaf(keys: list[int], values: list[bytes], next_leaf: int) -> bytearray:
    """Sarjallistaa lehtisolmun PAGE_SIZE-kokoiseksi sivuksi."""
    if len(keys) != len(values):
        raise ValueError("keys and values must have the same length")
    if len(keys) > LEAF_MAX_KEYS:
        raise ValueError(f"leaf can hold at most {LEAF_MAX_KEYS} keys, got {len(keys)}")
    page = bytearray(PAGE_SIZE)
    LEAF_HEADER.pack_into(page, 0, LEAF, len(keys), next_leaf)
    for i, (key, value) in enumerate(zip(keys, values)):
        if len(value) > MAX_VALUE_SIZE:
            raise ValueError(f"value is longer than {MAX_VALUE_SIZE} bytes")
        offset = LEAF_HEADER.size + i * LEAF_CELL.size
        LEAF_CELL.pack_into(page, offset, key, len(value), value)
    return page


def decode_leaf(page: bytes | bytearray) -> tuple[list[int], list[bytes], int]:
    """Purkaa lehtisivun: palauttaa (avaimet, arvot, seuraavan lehden sivu)."""
    _, count, next_leaf = LEAF_HEADER.unpack_from(page, 0)
    keys: list[int] = []
    values: list[bytes] = []
    for i in range(count):
        offset = LEAF_HEADER.size + i * LEAF_CELL.size
        key, length, padded = LEAF_CELL.unpack_from(page, offset)
        keys.append(key)
        values.append(padded[:length])  # leikataan täyte pois
    return keys, values, next_leaf


def encode_internal(keys: list[int], children: list[int]) -> bytearray:
    """Sarjallistaa sisäsolmun. children ovat lasten sivunumeroita."""
    if len(children) != len(keys) + 1:
        raise ValueError("internal node must have exactly one more child than keys")
    if len(keys) > INTERNAL_MAX_KEYS:
        raise ValueError(f"internal node can hold at most {INTERNAL_MAX_KEYS} keys, got {len(keys)}")
    page = bytearray(PAGE_SIZE)
    INTERNAL_HEADER.pack_into(page, 0, INTERNAL, len(keys))
    offset = INTERNAL_HEADER.size
    for child, key in zip(children, keys):
        INTERNAL_CELL.pack_into(page, offset, child, key)
        offset += INTERNAL_CELL.size
    CHILD.pack_into(page, offset, children[-1])
    return page


def decode_internal(page: bytes | bytearray) -> tuple[list[int], list[int]]:
    """Purkaa sisäsolmusivun: palauttaa (avaimet, lasten sivunumerot)."""
    _, count = INTERNAL_HEADER.unpack_from(page, 0)
    keys: list[int] = []
    children: list[int] = []
    offset = INTERNAL_HEADER.size
    for _ in range(count):
        child, key = INTERNAL_CELL.unpack_from(page, offset)
        children.append(child)
        keys.append(key)
        offset += INTERNAL_CELL.size
    (last_child,) = CHILD.unpack_from(page, offset)
    children.append(last_child)
    return keys, children
