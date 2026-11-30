# Flight Deal Alert

Kétnaponta lefutó figyelő, ami szól, ha Budapestről (BUD) van **olcsó, oda-vissza hosszú hétvégés repjegy bárhová** a következő ~4 hónapban.

- Indulás csütörtökön vagy pénteken, visszaút vasárnap
- Árküszöb: 40 000 Ft / fő, oda-vissza
- Célállomás: bárhová
- Értesítés: GitHub Issue (a GitHub e-mailben szól róla)

> **Állapot:** korai fázis. Egyelőre csak egy próbaszkript van (`api_probe.py`), ami lekéri és kiírja az API adatait. Szűrés, ütemezés (GitHub Actions) és értesítés még nincs.

## Adatforrás

[Travelpayouts / Aviasales Data API](https://support.travelpayouts.com/hc/en-us/articles/203956163), `aviasales/v3/prices_for_dates` végpont.

Az árak **gyorsítótárazottak** (az Aviasales felhasználóinak elmúlt napokban végzett kereséseiből), nem élő árak. A kiírt linken mindig ellenőrizd az aktuális árat.

## Beállítás

1. Python 3.11+ kell. Függőségek telepítése:

   ```powershell
   pip install -r requirements.txt
   ```

2. Szerezz egy API tokent: regisztrálj a [Travelpayouts](https://www.travelpayouts.com/)-on, a tokent a profilodban, az *API token* részben találod.

3. Másold le a mintát `.env` néven, és írd bele a tokent:

   ```powershell
   Copy-Item .env.example .env
   ```

   ```
   TRAVELPAYOUTS_TOKEN=a_te_tokened
   ```

   A `.env` a `.gitignore`-ban van, **soha ne commitold**. GitHub Actionsben majd a `TRAVELPAYOUTS_TOKEN` repo secretből fogja olvasni.

## Futtatás helyben

```powershell
python api_probe.py
```

Alapból a következő hónapra kéri le a BUD-ból induló legolcsóbb oda-vissza jegyeket HUF-ban, és táblázatban kiírja őket.

Kapcsolók:

| Kapcsoló | Jelentés | Alapérték |
|---|---|---|
| `--month YYYY-MM` | melyik hónapra kérjen | következő hónap |
| `--currency` | pénznem | `huf` |
| `--limit` | találatok száma (max 1000) | `50` |
| `--market` | adatforrás piaca, pl. `hu` | az API dönti el |
| `--raw` | a teljes JSON választ is kiírja | – |

Példa:

```powershell
python api_probe.py --month 2027-01 --limit 200
```
