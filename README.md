# Flight Deal Alert

Figyelő, ami megkeresi a Budapestről (BUD) induló **olcsó oda-vissza repjegyeket bárhová** a következő ~120 napban, és egy böngészhető weboldalt készít belőlük.

Két szintű „deal”:
- **Hétvégi deal:** indulás csütörtökön vagy pénteken, visszaút vasárnap, 40 000 Ft / fő alatt
- **Szuper deal:** bármelyik napokon, 20 000 Ft / fő alatt, legfeljebb 2 munkanappal

A szabályok a [`flightdeals/config.py`](flightdeals/config.py)-ban állíthatók.

Kétnaponta reggel egy GitHub Actions workflow lefut. Frissíti a weboldalt, és ha van új deal, **GitHub Issue-t nyit** róla, amiről a GitHub e-mailt küld. Egy utazásról csak egyszer szól, kivéve ha az ára legalább 10%-kal tovább csökken. Az állapot a `state/seen_deals.json`-ban van.

## GitHub Actions beállítása (egyszer)

1. **Token secret:** *Settings → Secrets and variables → Actions → New repository secret*. Név: `TRAVELPAYOUTS_TOKEN`, érték: a tokened.
2. **Első futtatás kézzel:** *Actions → Flight deal alert → Run workflow*. Utána magától fut kétnaponta 05:00 UTC-kor ([`.github/workflows/deal-alert.yml`](.github/workflows/deal-alert.yml)).
3. **E-mail értesítés:** a saját repódnál alapból „Watching” vagy. Ha mégsem jön levél, nézd meg a repó tetején a *Watch* gombot és a GitHub *Settings → Notifications* oldalát.

## Weboldal (GitHub Pages)

Minden futás teljesen újragenerálja a `docs/` mappát (`index.html` + `deals.json`). Az oldal egy rendezhető, szűrhető táblázat, ami telefonon is használható. Minden út mellett van egy „Szállások” gomb, ami kész Booking.com-keresést nyit (2 fő, az út dátumai, 8+ értékelés, legolcsóbb elöl). Jelzi, hogy melyik ár mikori, és hogy az előző futáshoz képest olcsóbb, drágább vagy új-e.

Bekapcsolás (egyszer): GitHubon *Settings → Pages → Build and deployment → Deploy from a branch → `main` / `/docs`*.

## Célfigyelő

A konkrét kiszemelt utak a [`goals.json`](goals.json)-ban vannak (indulási időszak, éjszakák, létszám, opcionális `max_price`, célállomások). A `goal_watch.py` naponta lefut ([`.github/workflows/goal-watch.yml`](.github/workflows/goal-watch.yml)), frissíti a `docs/celok/` oldalt, és issue-t nyit, ha egy célállomásra megjelenik az első ár, ha új legjobb ár van (legalább 3%-kal jobb), vagy ha egy célállomás legalább 10%-kal olcsóbb lett.

Új cél: vegyél fel egy új elemet egyedi `id`-vel. Lejárt célokat a figyelő magától kihagyja. **A `goals.json` és az oldal nyilvános**, ezért név vagy más személyes adat ne kerüljön bele.

```powershell
python goal_watch.py --dry-run
```

```powershell
python -m unittest tests.test_goals
```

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

Lekéri a következő ~120 nap jegyeit (havonta 1 API-hívás), és kiírja a hétvégi és a szuper dealeket. A `--dry-run` semmit nem ír. Nélküle a `docs/` mappát és a `state/seen_deals.json`-t is frissíti. Az `--issue-dir out` kapcsolóval az issue szövegét is megírja (ezt a workflow használja).

> Helyben inkább a `--dry-run`-t használd. Ha helyben futtatod nélküle és pusholod az állapotot, a workflow már nem fog szólni azokról a jegyekről.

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
