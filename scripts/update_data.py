"""Haalt recente Kamerstukken op uit het Open Data Portaal van de Tweede Kamer
(OData API, licentie CC0) en schrijft ze naar data/kamer.json."""
import datetime
import json
import re
import time
import urllib.error
import urllib.parse
import urllib.request

BASE = "https://gegevensmagazijn.tweedekamer.nl/OData/v4/2.0/Zaak"
SETS = {"wetten": "Wetgeving", "brieven": "Brief regering", "moties": "Motie"}


def lees_json(url, pogingen=4):
    """Haalt JSON op; probeert het opnieuw bij tijdelijke serverfouten (5xx)."""
    for i in range(pogingen):
        try:
            with urllib.request.urlopen(url, timeout=60) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code < 500 or i == pogingen - 1:
                raise
        except urllib.error.URLError:
            if i == pogingen - 1:
                raise
        time.sleep(10 * (i + 1))


def haal_op(soort):
    params = {
        "$filter": f"Soort eq '{soort}' and Verwijderd eq false",
        "$orderby": "GestartOp desc",
        "$top": "12",
        "$expand": "ZaakActor($select=ActorNaam,Functie,Relatie)",
    }
    url = BASE + "?" + urllib.parse.urlencode(params)
    return lees_json(url)["value"]


# De 18 departementen die sinds juni 2026 onderwerpen hebben ingediend.
# Ze staan altijd in de filter, ook als er op dit moment niets voor ligt.
MINISTERIES = [
    "Algemene Zaken",
    "Asiel en Migratie",
    "Binnenlandse Zaken en Koninkrijksrelaties",
    "Buitenlandse Handel en Ontwikkelingssamenwerking",
    "Buitenlandse Zaken",
    "Defensie",
    "Economische Zaken en Klimaat",
    "Financiën",
    "Infrastructuur en Waterstaat",
    "Justitie en Veiligheid",
    "Klimaat en Groene Groei",
    "Landbouw, Visserij, Voedselzekerheid en Natuur",
    "Langdurige Zorg, Jeugd en Sport",
    "Onderwijs, Cultuur en Wetenschap",
    "Sociale Zaken en Werkgelegenheid",
    "Volksgezondheid, Welzijn en Sport",
    "Volkshuisvesting en Ruimtelijke Ordening",
    "Werk en Participatie",
]
GEEN_MINISTERIE = "Geen ministerie gekoppeld"


def ministerie(z):
    for a in z.get("ZaakActor") or []:
        functie = (a.get("Functie") or "").strip()
        if a.get("Relatie") != "Indiener":
            continue
        if functie == "minister-president":
            return "Algemene Zaken"
        m = re.match(r"^(minister|staatssecretaris)\s+van\s+(.+)$", functie)
        if m:
            return m.group(2)
    return GEEN_MINISTERIE


def commissie_naar_ministerie(naam):
    naam = (naam or "").strip()
    if naam.startswith("vaste commissie voor "):
        naam = naam[len("vaste commissie voor "):]
    return naam if naam in MINISTERIES else "Overig"


def item(z):
    nummer = z.get("Nummer") or ""
    onderwerp = (z.get("Onderwerp") or "").strip()
    titel = z.get("Citeertitel") or z.get("Titel") or onderwerp
    return {
        "kamer": "TK",
        "nummer": nummer,
        "titel": titel[:200],
        "uitleg": onderwerp,
        "datum": (z.get("GestartOp") or "")[:10],
        "ministerie": ministerie(z),
        "status_tekst": "Vrijgegeven door de Kamer",
        "link": "https://www.tweedekamer.nl/zoeken?qry=" + nummer,
    }


ACTIVITEIT = "https://gegevensmagazijn.tweedekamer.nl/OData/v4/2.0/Activiteit"


def haal_debatten():
    vandaag = datetime.date.today().isoformat() + "T00:00:00Z"
    params = {
        # Plenaire debatten én commissiedebatten.
        "$filter": f"contains(Soort,'debat') and Verwijderd eq false and Datum ge {vandaag}",
        "$orderby": "Datum asc",
        "$top": "12",
    }
    url = ACTIVITEIT + "?" + urllib.parse.urlencode(params)
    rijen = lees_json(url)["value"]
    out = []
    for z in rijen:
        nummer = z.get("Nummer") or ""
        out.append({
            "kamer": "TK",
            "nummer": nummer,
            "titel": ((z.get("Onderwerp") or "").strip() or z.get("Soort") or "")[:200],
            "ministerie": commissie_naar_ministerie(z.get("Voortouwnaam")),
            "uitleg": f"{z.get('Soort') or 'Debat'}. Op de agenda van {z.get('Voortouwnaam') or 'de Kamer'}.",
            "datum": (z.get("Datum") or "")[:10],
            "status_tekst": "Status: " + (z.get("Status") or ""),
            "link": "https://www.tweedekamer.nl/zoeken?qry=" + nummer,
        })
    return out


def main():
    out = {
        "bron": "live",
        "bijgewerkt": datetime.date.today().isoformat(),
    }
    for sleutel, soort in SETS.items():
        out[sleutel] = [item(z) for z in haal_op(soort)]
    for m in out["moties"]:
        m["ministerie"] = GEEN_MINISTERIE
    out["ministeries"] = MINISTERIES + [GEEN_MINISTERIE]
    out["debatten"] = haal_debatten()
    with open("data/kamer.json", "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
