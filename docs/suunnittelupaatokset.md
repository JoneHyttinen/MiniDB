# Suunnittelupäätökset

Merkitse jokaiseen päätökseen, vahvistitko ehdotuksen vai muutitko sitä, ja miksi. Tämä on raportin "toteutus"-luvun runko.

## 1. Sivukoko: 4096 tavua
**Ehdotus.** Sama kuin useimpien käyttöjärjestelmien muistisivu ja tiedostojärjestelmän lohko, ja SQLiten oletus. Sivu luetaan ja kirjoitetaan aina kokonaisena.

## 2. Avaimet: 64-bittiset etumerkilliset kokonaisluvut
**Ehdotus.** `struct`-formaatti `<q` (little-endian). Kiinteä koko tekee sivuista yksinkertaisia. Merkkijonoavaimet ovat jatkokehitysidea.

## 3. Arvot: `bytes`, enintään 255 tavua
**Ehdotus.** Tallennetaan kiinteän kokoisiin soluihin: 1 tavu pituutta + 255 tavua dataa. Yhden lehtisolun koko on siis 8 + 1 + 255 = 264 tavua.

- Lehteen mahtuu (4096 − otsake) / 264 ≈ **15 avainta**.
- Sisäsolmun solu on 8 (avain) + 4 (lapsen sivunumero) = 12 tavua → noin **330 avainta**.

Kompromissi: kiinteät solut tuhlaavat tilaa lyhyillä arvoilla. Oikeat tietokannat käyttävät *slotted page* -rakennetta vaihtelevan kokoisille tietueille (Petrov, luku 3). Hyvä pohdittava kohta raporttiin.

## 4. Tavujärjestys: little-endian
**Ehdotus.** x86 ja ARM ovat little-endian, ja kaikki `struct`-formaatit alkavat `<`-merkillä, jolloin koko ja tasaus ovat ennustettavat (ei alustakohtaista paddingia).

## 5. Tiedoston otsikkosivu (sivu 0)
**Ehdotus.**

| Offset | Koko | Kenttä |
|---|---|---|
| 0 | 8 | taikaluku `b"MINIDB01"` |
| 8 | 4 | sivukoko |
| 12 | 4 | juurisolmun sivunumero |
| 16 | 4 | sivujen määrä |

## 6. Solmun otsake (jokaisen solmusivun alku)
**Ehdotus.** Solmun tyyppi (1 tavu: lehti/sisäsolmu), avainten määrä (2 tavua), lehdillä seuraavan lehden sivunumero (4 tavua, 0 = ei seuraavaa).

## 7. Rajaukset
- **Poistoa ei toteuteta.** Poisto vaatii solmujen yhdistämistä ja lainaamista, mikä on lisäystä monimutkaisempaa. Jatkokehitysidea.
- **Ei samanaikaisuutta.** Yksi prosessi, yksi säie.
