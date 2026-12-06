"""Pager: tietokantatiedoston lukeminen ja kirjoittaminen sivu kerrallaan (vaihe 3).

Tiedosto koostuu PAGE_SIZE-kokoisista sivuista. Sivu n alkaa tavusta
n * PAGE_SIZE. Sivu 0 on otsikkosivu, jonka alussa on HEADER-rakenne:

    offset 0   8 tavua  taikaluku b"MINIDB01"
    offset 8   4 tavua  sivukoko
    offset 12  4 tavua  juurisolmun sivunumero (0 = ei juurta)
    offset 16  4 tavua  sivujen määrä (otsikkosivu mukaan lukien)

Pager ei tiedä mitään B+-puusta: se käsittelee vain tavuja.
"""

from __future__ import annotations

import os
import struct

PAGE_SIZE = 4096
MAGIC = b"MINIDB01"
HEADER = struct.Struct("<8sIII")  # taikaluku, sivukoko, juurisivu, sivujen määrä


class Pager:
    def __init__(self, path: str | os.PathLike) -> None:
        self.path = path
        self.root_page = 0  # 0 = tietokanta on tyhjä
        self.num_pages = 1  # sivu 0 (otsikko) on aina olemassa
        if not os.path.exists(path) or os.path.getsize(path) == 0:
            self._file = open(path, "w+b")
            self._write_header()
            return

        self._file = open(path, "r+b")
        raw = self._file.read(HEADER.size)
        if len(raw) < HEADER.size:
            self._file.close()
            raise ValueError("file is too short to be a minidb database")
        magic, page_size, root_page, num_pages = HEADER.unpack(raw)
        if magic != MAGIC:
            self._file.close()
            raise ValueError("not a minidb database (wrong magic number)")
        if page_size != PAGE_SIZE:
            self._file.close()
            raise ValueError(f"unsupported page size {page_size}, expected {PAGE_SIZE}")
        self.root_page = root_page
        self.num_pages = num_pages

    def _write_header(self) -> None:
        """Kirjoittaa otsikkosivun (koko sivu, PAGE_SIZE tavua) tiedoston alkuun."""
        page = bytearray(PAGE_SIZE)
        HEADER.pack_into(page, 0, MAGIC, PAGE_SIZE, self.root_page, self.num_pages)
        self._file.seek(0)
        self._file.write(page)

    def read_page(self, page_no: int) -> bytearray:
        """Palauttaa sivun sisällön (aina tasan PAGE_SIZE tavua)."""
        self._check_page_no(page_no)
        self._file.seek(page_no * PAGE_SIZE)
        data = self._file.read(PAGE_SIZE)
        # Varattu mutta ei vielä kirjoitettu sivu: täydennetään nollilla.
        return bytearray(data.ljust(PAGE_SIZE, b"\0"))

    def write_page(self, page_no: int, data: bytes | bytearray) -> None:
        """Kirjoittaa sivun. data:n pituuden pitää olla tasan PAGE_SIZE."""
        if len(data) != PAGE_SIZE:
            raise ValueError(f"page data must be exactly {PAGE_SIZE} bytes, got {len(data)}")
        self._check_page_no(page_no)
        self._file.seek(page_no * PAGE_SIZE)
        self._file.write(data)

    def _check_page_no(self, page_no: int) -> None:
        """Heittää IndexErrorin, jos page_no ei ole varattu datasivu."""
        if page_no < 1 or page_no >= self.num_pages:
            raise IndexError(f"page {page_no} out of range 1..{self.num_pages - 1}")

    def allocate_page(self) -> int:
        """Varaa uuden sivun tiedoston loppuun ja palauttaa sen numeron."""
        page_no = self.num_pages
        self.num_pages += 1
        return page_no

    def reset(self) -> None:
        """Merkitsee kaikki datasivut vapaiksi (käytetään, kun koko puu kirjoitetaan uudelleen)."""
        self.num_pages = 1
        self.root_page = 0

    def flush(self) -> None:
        """Kirjoittaa otsikon, katkaisee tiedoston oikeaan kokoon ja pakottaa datan levylle."""
        self._write_header()
        self._file.truncate(self.num_pages * PAGE_SIZE)
        self._file.flush()
        os.fsync(self._file.fileno())

    def close(self) -> None:
        self.flush()
        self._file.close()
