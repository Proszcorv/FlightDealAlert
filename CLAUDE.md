# Flight Deal Alert – projektleírás Claude-nak

## Mit csinál
Kétnaponta lefut, és szól, ha Budapestről (BUD) van **olcsó, oda-vissza hosszú hétvégés repjegy bárhová** a következő ~4 hónapban.
Cél: Máté és a barátnője olcsón kiugorhasson valahova 3 napra.

## Szabályok a keresésre
- Indulás: **BUD** (csak Budapest).
- Út: indulás **csütörtökön vagy pénteken**, visszaút **vasárnap** (2–3 éjszaka).
- Időablak: mától számított kb. **120 nap**.
- Árküszöb: **40 000 Ft / fő, oda-vissza** alatt számít „olcsónak”.
- Célállomás: **bárhová** (nincs fix lista). Később lehet tiltólista/kedvenclista.
- Egy találatról csak egyszer szóljon (ugyanaz a cél + dátumpár ne jöjjön újra, kivéve ha az ár érdemben, pl. 10%-kal tovább csökkent).

## Adatforrás
- **Travelpayouts / Aviasales Data API** (ingyenes, regisztráció után token).
  - Elsődleges végpont: `https://api.travelpayouts.com/aviasales/v3/prices_for_dates`
    (origin=BUD, destination üresen vagy több hónapra lekérdezve, `one_way=false`, `currency=huf`, `sorting=price`).
  - Ellenőrizd a dokumentációban a pontos paramétereket és a rate limitet, mielőtt kódot írsz rá:
    https://support.travelpayouts.com/hc/en-us/articles/203956163
- Az adat **gyorsítótárazott** (az elmúlt ~48 óra keresései), nem élő ár – az értesítésben ezt jelezni kell, és linkelni egy foglalási/keresési oldalt, ahol az aktuális ár ellenőrizhető.
- Ha a HUF valuta nem támogatott, kérj EUR-ban, és váltsd át egy beállítható árfolyammal.

## Technológia
- **Python 3.12**, egyetlen szkript (`deal_alert.py`) + kevés segédmodul, `requests`.
- Futtatás: **GitHub Actions** ütemezett workflow (cron, kétnaponta reggel), mint Máté SnowReports projektjében.
- Állapot (már bejelentett ajánlatok): `state/seen_deals.json`, amit a workflow visszacommitol a repóba.
- Értesítés (első verzió): a workflow **GitHub Issue-t nyit** a találatokkal → a GitHub e-mailben értesíti Mátét. Így nem kell SMTP-jelszó.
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
