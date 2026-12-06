"""Levylle tallentuva tietokanta (vaihe 3).

Toimintaperiaate (snapshot-tallennus):
- Avattaessa koko puu luetaan sivuilta muistiin tavallisiksi
  LeafNode/InternalNode-olioiksi, ja kaikki operaatiot tehdään
  vaiheen 2 BPlusTree-luokalla.
- Tallennettaessa (save/close) koko puu kirjoitetaan sivuiksi uudelleen.

Oikeat tietokannat lukevat sivuja tarvittaessa (lazy loading) ja
kirjoittavat vain muuttuneet sivut. Tämä on hyvä raportin pohdintakohta:
mitä snapshot-mallista seuraa ison tietokannan tai kesken tallennuksen
kaatumisen kannalta (-> write-ahead log)?
"""

from __future__ import annotations

import os
from collections.abc import Iterator

from minidb.btree import BPlusTree, InternalNode, LeafNode
from minidb.node_format import (
    LEAF,
    LEAF_MAX_KEYS,
    MAX_VALUE_SIZE,
    decode_internal,
    decode_leaf,
    encode_internal,
    encode_leaf,
    node_type,
)
from minidb.pager import Pager

Node = LeafNode | InternalNode


class Database:
    def __init__(self, path: str | os.PathLike) -> None:
        self._pager = Pager(path)
        # Sama aste molemmille solmutyypeille: lehteen mahtuu 15 avainta,
        # ja sisäsolmuun mahtuisi 340, joten 15 riittää kumpaankin.
        self._tree = BPlusTree(order=LEAF_MAX_KEYS)
        if self._pager.root_page != 0:
            self._tree.root = self._load(self._pager.root_page)

    def get(self, key: int) -> bytes | None:
        return self._tree.get(key)

    def insert(self, key: int, value: bytes) -> None:
        if len(value) > MAX_VALUE_SIZE:
            raise ValueError(f"value is longer than {MAX_VALUE_SIZE} bytes")
        self._tree.insert(key, value)

    def range(self, lo: int, hi: int) -> Iterator[tuple[int, bytes]]:
        return self._tree.range(lo, hi)

    def __len__(self) -> int:
        return len(self._tree)

    def _load(self, root_page: int) -> Node:
        """Lukee puun levyltä alkaen juurisivusta ja palauttaa juurisolmun."""
        # {sivunumero: (lehti, seuraavan lehden sivunumero)}
        leaves: dict[int, tuple[LeafNode, int]] = {}

        def load(page_no: int) -> Node:
            page = self._pager.read_page(page_no)
            if node_type(page) == LEAF:
                keys, values, next_page = decode_leaf(page)
                leaf = LeafNode(keys=keys, values=values)
                leaves[page_no] = (leaf, next_page)
                return leaf
            keys, child_pages = decode_internal(page)
            children = [load(child) for child in child_pages]
            return InternalNode(keys=keys, children=children)

        root = load(root_page)

        # Next-linkit voidaan yhdistää vasta, kun kaikki lehdet ovat muistissa.
        for leaf, next_page in leaves.values():
            leaf.next = leaves[next_page][0] if next_page != 0 else None

        return root

    def save(self) -> None:
        """Kirjoittaa koko puun levylle."""
        self._pager.reset()

        # 1. kierros: varataan jokaiselle solmulle sivu. Lehden pitää tietää
        #    seuraavan lehden sivunumero ennen kuin se voidaan kirjoittaa.
        nodes: list[Node] = []
        page_of: dict[int, int] = {}  # {id(solmu): sivunumero}
        stack: list[Node] = [self._tree.root]
        while stack:
            node = stack.pop()
            page_of[id(node)] = self._pager.allocate_page()
            nodes.append(node)
            if isinstance(node, InternalNode):
                stack.extend(reversed(node.children))

        # 2. kierros: sarjallistetaan ja kirjoitetaan solmut.
        for node in nodes:
            if isinstance(node, LeafNode):
                next_page = page_of[id(node.next)] if node.next is not None else 0
                page = encode_leaf(node.keys, node.values, next_page)
            else:
                child_pages = [page_of[id(child)] for child in node.children]
                page = encode_internal(node.keys, child_pages)
            self._pager.write_page(page_of[id(node)], page)

        self._pager.root_page = page_of[id(self._tree.root)]
        self._pager.flush()

    def close(self) -> None:
        self.save()
        self._pager.close()

    def __enter__(self) -> Database:
        return self

    def __exit__(self, *exc: object) -> None:
        self.close()
