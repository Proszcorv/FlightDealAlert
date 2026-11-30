# Flight Deal Alert

Figyelő, ami megkeresi a Budapestről (BUD) induló **olcsó oda-vissza repjegyeket bárhová** a következő ~120 napban, és egy böngészhető weboldalt készít belőlük.

Két szintű „deal”:
- **Hétvégi deal:** indulás csütörtökön vagy pénteken, visszaút vasárnap, 40 000 Ft / fő alatt
- **Szuper deal:** bármelyik napokon, 20 000 Ft / fő alatt, legfeljebb 2 munkanappal

A szabályok a [`flightdeals/config.py`](flightdeals/config.py)-ban állíthatók.

> **Állapot:** a keresés, a szűrés és a weboldal kész. Ütemezés (GitHub Actions) és értesítés (GitHub Issue) még nincs.

## Weboldal (GitHub Pages)

Minden futás teljesen újragenerálja a `docs/` mappát (`index.html` + `deals.json`). Az oldal egy rendezhető, szűrhető táblázat, ami telefonon is használható. Jelzi, hogy melyik ár mikori, és hogy az előző futáshoz képest olcsóbb, drágább vagy új-e.

Bekapcsolás (egyszer): GitHubon *Settings → Pages → Build and deployment → Deploy from a branch → `main` / `/docs`*.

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
python deal_alert.py --dry-run
```

Lekéri a következő ~120 nap jegyeit (havonta 1 API-hívás), és kiírja a hétvégi és a szuper dealeket. A `--dry-run` semmit nem ír. Nélküle a `docs/` mappát is újragenerálja.

Az oldal helyi megtekintése (a `deals.json` betöltése miatt kell hozzá egy kis szerver):

```powershell
python -m http.server 8000 --directory docs
```

Majd böngészőben: http://localhost:8000

### Próbaszkript

Az `api_probe.py` egy hónap nyers API-adatát írja ki, hibakereséshez:

```powershell
python api_probe.py
```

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
