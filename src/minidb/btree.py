"""B+-puu (vaihe 2: muistissa toimiva versio).

Tämä tiedosto on runko: rajapinta ja solmuluokat on määritelty, mutta
algoritmit (haku, lisäys, split, välihaku) toteutat itse. Testit
tiedostossa tests/test_btree.py kertovat, milloin toteutus on valmis.

Rakenne:
- Lehtisolmut (LeafNode) sisältävät avaimet ja arvot järjestyksessä
  sekä linkin seuraavaan lehteen (välihakua varten).
- Sisäsolmut (InternalNode) sisältävät erotinavaimet ja lapsiosoittimet.
  Sääntö: len(children) == len(keys) + 1, ja lapsessa children[i]
  kaikki avaimet ovat < keys[i] ja >= keys[i-1].
- Puun aste (order) = solmun suurin sallittu avainmäärä. Kun solmuun
  tulisi order + 1 avainta, se jaetaan kahtia.
"""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass, field
from bisect import bisect_left, bisect_right


@dataclass
class LeafNode:
    keys: list[int] = field(default_factory=list)
    values: list[bytes] = field(default_factory=list)
    next: LeafNode | None = None


@dataclass
class InternalNode:
    keys: list[int] = field(default_factory=list)
    children: list[LeafNode | InternalNode] = field(default_factory=list)


Node = LeafNode | InternalNode


class BPlusTree:
    def __init__(self, order: int = 4) -> None:
        if order < 3:
            raise ValueError("order must be at least 3")
        self.order = order
        self.root: Node = LeafNode()

    def _find_leaf(self, key: int) -> LeafNode:
        node = self.root
        while isinstance(node, InternalNode):
            node = node.children[bisect_right(node.keys, key)]
        return node

    @staticmethod
    def _split_leaf(leaf: LeafNode) -> tuple[int, LeafNode]:
        mid = len(leaf.keys) // 2
        right = LeafNode(
            keys=leaf.keys[mid:],
            values=leaf.values[mid:],
            next=leaf.next,
        )
        del leaf.keys[mid:]
        del leaf.values[mid:]
        leaf.next = right
        return right.keys[0], right

    @staticmethod
    def _split_internal(node: InternalNode) -> tuple[int, InternalNode]:
        mid = len(node.keys) // 2
        sep = node.keys[mid]
        right = InternalNode(
            keys=node.keys[mid + 1:],
            children=node.children[mid + 1:],
        )
        del node.keys[mid:]
        del node.children[mid + 1:]
        return sep, right

    def get(self, key: int) -> bytes | None:
        """Palauttaa avaimen arvon tai None, jos avainta ei ole."""
        leaf = self._find_leaf(key)
        i = bisect_left(leaf.keys, key)
        if i < len(leaf.keys) and leaf.keys[i] == key:
            return leaf.values[i]
        return None

    def insert(self, key: int, value: bytes) -> None:
        """Lisää avaimen. Jos avain on jo olemassa, arvo korvataan."""
        # 1. Etsi oikea lehti ja muista reitti (polku juuresta lehteen).
        path: list[tuple[InternalNode, int]] = []
        node = self.root
        while isinstance(node, InternalNode):
            i = bisect_right(node.keys, key)
            path.append((node, i))
            node = node.children[i]
        leaf = node

        # 2. Lisää avain järjestykseen.
        i = bisect_left(leaf.keys, key)
        if i < len(leaf.keys) and leaf.keys[i] == key:
            leaf.values[i] = value  # korvaa olemassa oleva arvo
            return
        leaf.keys.insert(i, key)
        leaf.values.insert(i, value)
        if len(leaf.keys) <= self.order:
            return  # ei tarvitse jakaa

        # 3. Jos lehti on liian täysi, jaa se ja vie erotinavain
        #    vanhemmalle. Toista ylöspäin tarvittaessa.
        sep, right = self._split_leaf(leaf)
        while path:
            parent, index = path.pop()
            parent.keys.insert(index, sep)
            parent.children.insert(index + 1, right)
            if len(parent.keys) <= self.order:
                return  # ei tarvitse jakaa
            sep, right = self._split_internal(parent)

        # 4. Jos juuri jaetaan, luo uusi juuri (puu kasvaa korkeutta).
        self.root = InternalNode(keys=[sep], children=[self.root, right])


    def range(self, lo: int, hi: int) -> Iterator[tuple[int, bytes]]:
        """Palauttaa (avain, arvo)-parit, joille lo <= avain < hi, järjestyksessä."""
        leaf: LeafNode | None = self._find_leaf(lo)
        i = bisect_left(leaf.keys, lo)
        while leaf is not None:
            while i < len(leaf.keys):
                if leaf.keys[i] >= hi:
                    return
                yield leaf.keys[i], leaf.values[i]
                i += 1
            leaf = leaf.next
            i = 0

    def __len__(self) -> int:
        return sum(len(leaf.keys) for leaf in self._leaves())

    def _leaves(self) -> Iterator[LeafNode]:
        node = self.root
        while isinstance(node, InternalNode):
            node = node.children[0]
        leaf: LeafNode | None = node
        while leaf is not None:
            yield leaf
            leaf = leaf.next

    def check_invariants(self) -> None:
        """Tarkistaa puun rakenteen. Kutsutaan testeistä; heittää AssertionErrorin."""
        leaf_depths: set[int] = set()

        def visit(node: Node, lo: int | None, hi: int | None, depth: int) -> None:
            assert node.keys == sorted(node.keys), "avaimet eivät ole järjestyksessä"
            assert len(node.keys) <= self.order, "solmussa liikaa avaimia"
            for k in node.keys:
                assert lo is None or k >= lo, "avain alirajan alapuolella"
                assert hi is None or k < hi, "avain ylärajan yläpuolella"
            if isinstance(node, LeafNode):
                assert len(node.keys) == len(node.values)
                leaf_depths.add(depth)
                return
            assert len(node.children) == len(node.keys) + 1
            bounds = [lo, *node.keys, hi]
            for i, child in enumerate(node.children):
                visit(child, bounds[i], bounds[i + 1], depth + 1)

        visit(self.root, None, None, 0)
        assert len(leaf_depths) == 1, "lehdet eri syvyyksillä"
        all_keys = [k for leaf in self._leaves() for k in leaf.keys]
        assert all_keys == sorted(set(all_keys)), "lehtiketju rikki tai duplikaatteja"
