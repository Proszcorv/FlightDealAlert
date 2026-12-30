# Flight Deal Alert – projektleírás Claude-nak

## Mit csinál
Kétnaponta lefut, és szól, ha Budapestről (BUD) van **olcsó, oda-vissza hosszú hétvégés repjegy bárhová** a következő ~4 hónapban.
Cél: Máté és a barátnője olcsón kiugorhasson valahova 3 napra.

## Szabályok a keresésre
- Indulás: **BUD** (csak Budapest).
- Időablak: mától számított kb. **120 nap**.
- Célállomás: **bárhová** (nincs fix lista). Később lehet tiltólista/kedvenclista.
- Lekérdezés: havonta 1 hívás (`departure_at=YYYY-MM`, `limit=1000`), a szűrés helyben történik → ~5 hívás / futás.

### Értesítés – két szint
1. **Hétvégi deal:** indulás **csütörtökön vagy pénteken**, visszaút **vasárnap**, ár **40 000 Ft / fő, oda-vissza** alatt.
2. **Szuper deal (bármelyik napokon):** ár **20 000 Ft / fő, oda-vissza** alatt, ÉS az út **legfeljebb 2 munkanapot** érint (hétfő–péntek napok száma az indulás és a visszaút napja között, mindkettőt beleértve). Célállomásonként csak a legolcsóbb.
- Egy találatról csak egyszer szóljon (ugyanaz a cél + dátumpár ne jöjjön újra, kivéve ha az ár érdemben, pl. 10%-kal tovább csökkent).
- Később ötlet: relatív küszöb („a szokásos ár fele”), ha már van árelőzmény.

### Böngészhető lista – GitHub Pages
- A repó **publikus**, a lista egy **GitHub Pages** oldal (ingyenes). Minden publikus: oldal, kód, issue-k – ezért ezekbe soha ne kerüljön titok vagy személyes adat, csak jegyadat.
- Minden futás **teljesen újragenerálja** a főoldalt (nem hozzáfűz; a `docs/celok/` a célfigyelőé, ahhoz nem nyúl): `docs/index.html` (egyetlen statikus oldal, beágyazott CSS/JS, külső függőség nélkül) + `docs/deals.json` (az adat). A Pages a `main` ág `/docs` mappájából szolgál ki.
- Az oldal: rendezhető/szűrhető táblázat (célállomás, ár, indulás/visszaút napja, munkanapok száma, hétvégi/szuper jelölés, link), mobilon is használható.
- Mutassa: utolsó frissítés ideje, az egyes árak keresési dátuma (milyen régi az adat), és az előző futáshoz képesti árváltozás (↓/↑/új) – az előző `deals.json` alapján, extra API-hívás nélkül.
- **Szállások gomb** minden útnál (0 éjszakásnál nem): kész Booking.com-keresést nyit, API és kulcs nélkül. 2 felnőtt, 1 szoba, az út dátumai, 8+ értékelés, max. 5 km a központtól, saját fürdőszoba, ár szerint növekvő (`hotelLink` a `site_template.html`-ben).
- Elmúlt indulási dátumú sorok ne szerepeljenek. Jól látható figyelmeztetés: gyorsítótárazott ár, a linken ellenőrizd.

- **Jegylinkek:** Google Járatkereső magyarul, forintban, 1 főre (`live_price_link` a `rules.py`-ban). Az Aviasales nem fogad el pénznemet a linkben, ezért az csak forráslink (`source_link`).

### Célfigyelő – konkrét utak
- `goals.json`: kiszemelt utak (indulási időszak, éjszakák, létszám, célállomások). `goal_watch.py` + `flightdeals/goals.py`, naponta fut (`goal-watch.yml`), célállomásonként és havonta 1 hívás.
- Oldal: `docs/celok/` (`goals_template.html`), állapot és ártörténet: `state/goals.json`.
- Sorrend: ár (5 000 Ft-os lépcsőnként), azon belül közelség. A „majdnem jó” utak csak az oldalon látszanak.
- Értesítés (issue): első ár egy célállomásra, új legjobb ár (min. 3%), vagy min. 10% esés.
- Minden cél nyilvános. Később ötlet: privát célok a barátoknak, ezek soha ne kerüljenek a publikus repóba, oldalra vagy issue-ba.

## Adatforrás
- **Travelpayouts / Aviasales Data API** (ingyenes, regisztráció után token).
  - Elsődleges végpont: `https://api.travelpayouts.com/aviasales/v3/prices_for_dates`
    (origin=BUD, destination üresen vagy több hónapra lekérdezve, `one_way=false`, `currency=huf`, `sorting=price`).
  - Ellenőrizd a dokumentációban a pontos paramétereket és a rate limitet, mielőtt kódot írsz rá:
    https://support.travelpayouts.com/hc/en-us/articles/203956163
- Az adat **gyorsítótárazott** (az elmúlt ~48 óra keresései, de a gyakorlatban akár 7 napos is lehet; a link `search_date` paramétere mutatja), nem élő ár – az értesítésben ezt jelezni kell, és linkelni egy foglalási/keresési oldalt, ahol az aktuális ár ellenőrizhető.
- Ha a HUF valuta nem támogatott, kérj EUR-ban, és váltsd át egy beállítható árfolyammal.

## Technológia
- **Python 3.12**, egyetlen szkript (`deal_alert.py`) + kevés segédmodul, `requests`.
- Futtatás: **GitHub Actions** ütemezett workflow (cron, kétnaponta reggel), mint Máté SnowReports projektjében.
- Állapot (már bejelentett ajánlatok): `state/seen_deals.json`, amit a workflow visszacommitol a repóba.
- Értesítés (első verzió): a workflow **GitHub Issue-t nyit** a találatokkal → a GitHub e-mailben értesíti Mátét. Így nem kell SMTP-jelszó.
  - Megvalósítás: `deal_alert.py --issue-dir out` megírja az `out/issue_title.txt` + `out/issue_body.md` fájlt (csak ha van új deal), a workflow `gh issue create`-tel nyitja meg. Az `out/` gitignore-olt.
  - Később opció: Telegram bot vagy e-mail.

## BIZTONSÁG – kötelező
- **Soha ne kerüljön jelszó, token vagy API-kulcs a kódba vagy a repóba.**
- A Travelpayouts token: GitHub **Secrets** (`TRAVELPAYOUTS_TOKEN`), helyben `.env` fájl, ami a `.gitignore`-ban van.
- Commit előtt mindig ellenőrizd, hogy nincs-e titok a változtatásokban.

## Munkamód
- Kis lépésekben haladj, minden lépés után működő állapot + commit érthető üzenettel.
- Legyen `--dry-run` kapcsoló, ami nem nyit issue-t és nem ír állapotot, csak kiírja a találatokat.
- Legyen egy egyszerű `README.md` (mit csinál, hogyan kell beállítani a tokent, hogyan futtatható helyben).
- Máté magyarul kommunikál; a kód és a commitok lehetnek angolul.
