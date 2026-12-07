import io

import pytest

from minidb.cli import CommandError, execute, format_value, main, repl
from minidb.database import Database


def test_insert_get_range_count(tmp_path):
    with Database(tmp_path / "t.db") as db:
        assert execute(db, ["insert", "2", "two"]) == "OK"
        assert execute(db, ["insert", "1", "hello world"]) == "OK"
        assert execute(db, ["get", "1"]) == "hello world"
        assert execute(db, ["get", "99"]) == "(not found)"
        assert execute(db, ["count"]) == "2"
        assert execute(db, ["range", "0", "2"]) == "1\thello world\n(1 rows)"


def test_errors(tmp_path):
    with Database(tmp_path / "t.db") as db:
        with pytest.raises(CommandError):
            execute(db, ["nope"])
        with pytest.raises(CommandError):
            execute(db, ["get", "abc"])
        with pytest.raises(CommandError):
            execute(db, ["insert", "1"])
        with pytest.raises(CommandError):
            execute(db, ["insert", "1", "x" * 256])


def test_format_value_falls_back_to_hex():
    assert format_value(b"abc") == "abc"
    assert format_value(b"\xff\x00") == "0xff00"


def test_repl_reads_commands_until_exit(tmp_path):
    stdin = io.StringIO('insert 5 "a b"\nget 5\nbogus\nexit\nget 5\n')
    stdout = io.StringIO()
    with Database(tmp_path / "t.db") as db:
        repl(db, stdin, stdout)
    assert stdout.getvalue() == "OK\na b\nerror: unknown command 'bogus' (type 'help')\n"


def test_main_one_shot_persists(tmp_path, capsys):
    path = str(tmp_path / "t.db")
    assert main([path, "insert", "7", "seven"]) == 0
    assert main([path, "get", "7"]) == 0
    assert capsys.readouterr().out == "OK\nseven\n"
    assert main([path, "get", "x"]) == 1


def test_main_rejects_non_database(tmp_path, capsys):
    path = tmp_path / "bad.db"
    path.write_bytes(b"garbage" * 1000)
    assert main([str(path), "count"]) == 1
