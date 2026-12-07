"""Komentorivikäyttöliittymä minidb-tietokannalle.

Käyttö:
    python -m minidb data.db                 interaktiivinen tila
    python -m minidb data.db get 5           yksittäinen komento
    python -m minidb data.db insert 5 hello

Komennot:
    insert KEY VALUE   lisää tai päivittää avaimen (VALUE enintään 255 tavua UTF-8:na)
    get KEY            hakee avaimen arvon
    range LO HI        listaa avaimet väliltä LO <= avain < HI
    count              avainten määrä
    save               tallentaa tietokannan levylle
    help               näyttää ohjeen
    exit / quit        tallentaa ja lopettaa
"""

from __future__ import annotations

import shlex
import sys
from collections.abc import Callable

from minidb.database import Database

HELP = """\
Komennot:
  insert KEY VALUE   lisää tai päivittää avaimen (VALUE enintään 255 tavua)
  get KEY            hakee avaimen arvon
  range LO HI        listaa avaimet väliltä LO <= avain < HI
  count              avainten määrä
  save               tallentaa tietokannan levylle
  help               näyttää tämän ohjeen
  exit, quit         tallentaa ja lopettaa
Arvot, joissa on välilyöntejä, laitetaan lainausmerkkeihin: insert 1 "hello world\""""


class CommandError(Exception):
    """Virheellinen komento tai argumentti; viesti näytetään käyttäjälle."""


class ExitRequested(Exception):
    """Käyttäjä pyysi lopettamaan interaktiivisen tilan."""


def format_value(value: bytes) -> str:
    """Näyttää arvon tekstinä, jos se on UTF-8:aa, muuten heksana."""
    try:
        return value.decode("utf-8")
    except UnicodeDecodeError:
        return "0x" + value.hex()


def _parse_int(text: str, name: str) -> int:
    try:
        return int(text)
    except ValueError:
        raise CommandError(f"{name} must be an integer, got {text!r}") from None


def _expect_args(args: list[str], count: int, usage: str) -> None:
    if len(args) != count:
        raise CommandError(f"usage: {usage}")


def _cmd_insert(db: Database, args: list[str]) -> str:
    _expect_args(args, 2, "insert KEY VALUE")
    key = _parse_int(args[0], "KEY")
    try:
        db.insert(key, args[1].encode("utf-8"))
    except ValueError as e:
        raise CommandError(str(e)) from None
    return "OK"


def _cmd_get(db: Database, args: list[str]) -> str:
    _expect_args(args, 1, "get KEY")
    value = db.get(_parse_int(args[0], "KEY"))
    return "(not found)" if value is None else format_value(value)


def _cmd_range(db: Database, args: list[str]) -> str:
    _expect_args(args, 2, "range LO HI")
    lo = _parse_int(args[0], "LO")
    hi = _parse_int(args[1], "HI")
    lines = [f"{key}\t{format_value(value)}" for key, value in db.range(lo, hi)]
    lines.append(f"({len(lines)} rows)")
    return "\n".join(lines)


def _cmd_count(db: Database, args: list[str]) -> str:
    _expect_args(args, 0, "count")
    return str(len(db))


def _cmd_save(db: Database, args: list[str]) -> str:
    _expect_args(args, 0, "save")
    db.save()
    return "saved"


def _cmd_help(db: Database, args: list[str]) -> str:
    return HELP


def _cmd_exit(db: Database, args: list[str]) -> str:
    raise ExitRequested


COMMANDS: dict[str, Callable[[Database, list[str]], str]] = {
    "insert": _cmd_insert,
    "get": _cmd_get,
    "range": _cmd_range,
    "count": _cmd_count,
    "save": _cmd_save,
    "help": _cmd_help,
    "exit": _cmd_exit,
    "quit": _cmd_exit,
}


def execute(db: Database, argv: list[str]) -> str:
    """Suorittaa yhden komennon (jo pilkottuna sanoiksi) ja palauttaa tulosteen."""
    if not argv:
        return ""
    name, *args = argv
    handler = COMMANDS.get(name.lower())
    if handler is None:
        raise CommandError(f"unknown command {name!r} (type 'help')")
    return handler(db, args)


def repl(db: Database, stdin=sys.stdin, stdout=sys.stdout) -> None:
    """Interaktiivinen tila: lukee komentoja, kunnes tulee exit tai EOF."""
    interactive = stdin.isatty()
    if interactive:
        print("minidb – type 'help' for commands, 'exit' to quit", file=stdout)
    while True:
        if interactive:
            print("minidb> ", end="", file=stdout, flush=True)
        line = stdin.readline()
        if not line:  # EOF (Ctrl-D tai syötteen loppu)
            if interactive:
                print(file=stdout)
            return
        try:
            output = execute(db, shlex.split(line))
        except ExitRequested:
            return
        except (CommandError, ValueError) as e:  # ValueError: shlex, esim. pariton lainausmerkki
            print(f"error: {e}", file=stdout)
            continue
        if output:
            print(output, file=stdout)


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__.strip())
        return 0 if argv else 2

    path, command = argv[0], argv[1:]
    try:
        db = Database(path)
    except (OSError, ValueError) as e:
        print(f"error: cannot open {path}: {e}", file=sys.stderr)
        return 1

    with db:
        if not command:
            try:
                repl(db)
            except KeyboardInterrupt:
                print()
            return 0
        try:
            output = execute(db, command)
        except ExitRequested:
            return 0
        except CommandError as e:
            print(f"error: {e}", file=sys.stderr)
            return 1
        if output:
            print(output)
    return 0


if __name__ == "__main__":
    sys.exit(main())
