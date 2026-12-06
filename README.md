# minidb

Yksinkertainen avain-arvo-tietokantamoottori Pythonilla. Ytimenä B+-puu-indeksi ja levylle kiinteän kokoisina sivuina tallentuva data.

Ohjelmistokehityksen teknologioita -kurssin harjoitustyö, Haaga-Helia.

## Käyttöönotto

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
pytest
```

## Rakenne

```
src/minidb/      moottorin lähdekoodi
tests/           pytest-testit
docs/            suunnittelupäätökset
benchmarks/      suorituskykymittaukset (vaihe 4)
OPPIMISPAIVAKIRJA.md
```

## Lähteet

- cstack: [Let's build a Simple Database](https://cstack.github.io/db_tutorial/)
- Alex Petrov: Database Internals (O'Reilly, 2019)
