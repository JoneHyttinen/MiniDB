import pytest

from minidb.pager import HEADER, MAGIC, PAGE_SIZE, Pager


def test_new_file_gets_header(tmp_path):
    path = tmp_path / "test.db"
    pager = Pager(path)
    pager.close()
    data = path.read_bytes()
    assert len(data) == PAGE_SIZE
    magic, page_size, root, num_pages = HEADER.unpack_from(data, 0)
    assert (magic, page_size, root, num_pages) == (MAGIC, PAGE_SIZE, 0, 1)


def test_allocate_and_roundtrip(tmp_path):
    pager = Pager(tmp_path / "test.db")
    p1 = pager.allocate_page()
    p2 = pager.allocate_page()
    assert (p1, p2) == (1, 2)
    page = bytearray(PAGE_SIZE)
    page[0:5] = b"hello"
    pager.write_page(p2, page)
    assert pager.read_page(p2) == page
    assert pager.read_page(p1) == bytearray(PAGE_SIZE)  # varattu, ei kirjoitettu
    pager.close()


def test_data_survives_reopen(tmp_path):
    path = tmp_path / "test.db"
    pager = Pager(path)
    p = pager.allocate_page()
    pager.write_page(p, bytes([7]) * PAGE_SIZE)
    pager.root_page = p
    pager.close()

    pager = Pager(path)
    assert pager.root_page == p
    assert pager.num_pages == 2
    assert pager.read_page(p) == bytes([7]) * PAGE_SIZE
    pager.close()
    assert path.stat().st_size == 2 * PAGE_SIZE


def test_reset_shrinks_file(tmp_path):
    path = tmp_path / "test.db"
    pager = Pager(path)
    for _ in range(5):
        pager.write_page(pager.allocate_page(), bytearray(PAGE_SIZE))
    pager.reset()
    pager.write_page(pager.allocate_page(), bytearray(PAGE_SIZE))
    pager.close()
    assert path.stat().st_size == 2 * PAGE_SIZE


def test_invalid_access(tmp_path):
    pager = Pager(tmp_path / "test.db")
    with pytest.raises(IndexError):
        pager.read_page(0)  # otsikkosivu ei ole datasivu
    with pytest.raises(IndexError):
        pager.read_page(1)  # ei vielä varattu
    p = pager.allocate_page()
    with pytest.raises(ValueError):
        pager.write_page(p, b"too short")
    pager.close()


def test_rejects_non_minidb_file(tmp_path):
    path = tmp_path / "other.db"
    path.write_bytes(b"NOTADB!!" + bytes(PAGE_SIZE - 8))
    with pytest.raises(ValueError):
        Pager(path)
