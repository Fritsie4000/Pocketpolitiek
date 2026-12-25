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


BESLUIT = "https://gegevensmagazijn.tweedekamer.nl/OData/v4/2.0/Besluit"
# De start van het kabinet-Jetten: 23 februari 2026, Nederlandse tijd.
BEGIN = "2026-02-22T23:00:00Z"


def haal_besluiten(soort):
    """Alle stemmingsbesluiten (aangenomen of verworpen) sinds BEGIN."""
    rijen, skip = [], 0
    while True:
        params = {
            "$filter": f"BesluitSoort eq '{soort}' and Agendapunt/Activiteit/Datum ge {BEGIN} and Verwijderd eq false",
            "$orderby": "Id",
            "$top": "250",
            "$skip": str(skip),
            "$expand": "Agendapunt($expand=Activiteit)",
        }
        blok = lees_json(BESLUIT + "?" + urllib.parse.urlencode(params))["value"]
        rijen += blok
        if len(blok) < 250:
            return rijen
        skip += 250


def categorie(onderwerp):
    o = (onderwerp or "").lower()
    if "motie" in o and ("ingediend" in o or o.startswith(("stemmingen", "hoofdelijke stemmingen"))):
        return "motie"
    if "begrotingsstaat" in o or "begrotingsstaten" in o:
        return "begroting"
    return "wet"


def resultaten():
    """Stand van zaken sinds het begin van het parlementaire jaar.

    Een agendapunt telt als verworpen alleen als er géén aangenomen besluit bij hoort.
    Anders gaat het om een verworpen amendement of motie binnen een voorstel dat wel is aangenomen.
    """
    uit = {"sinds": "2026-02-23"}
    aangenomen_ids, verzameld = set(), {}
    for sleutel, soort in (("aangenomen", "Stemmen - aangenomen"), ("aangenomen", "Stemmen - zonder stemming aannemen"), ("verworpen", "Stemmen - verworpen")):
        wetten, begrotingen, moties = verzameld.setdefault(sleutel, ({}, {}, set()))
        for b in haal_besluiten(soort):
            ap = b.get("Agendapunt") or {}
            act = ap.get("Activiteit") or {}
            cat = categorie(ap.get("Onderwerp"))
            if cat == "motie":
                moties.add(ap.get("Id"))
                continue
            if sleutel == "aangenomen":
                aangenomen_ids.add(ap.get("Id"))
            elif ap.get("Id") in aangenomen_ids:
                continue
            doel = wetten if cat == "wet" else begrotingen
            doel.setdefault(ap.get("Id"), {
                "titel": (ap.get("Onderwerp") or "").strip()[:200],
                "datum": (act.get("Datum") or "")[:10],
                "link": "https://www.tweedekamer.nl/zoeken?qry=" + (act.get("Nummer") or ""),
            })
        uit[sleutel] = {
            "wetten": sorted(wetten.values(), key=lambda x: x["datum"]),
            "begrotingen": sorted(begrotingen.values(), key=lambda x: x["datum"]),
            "moties_aantal": len(moties),
        }
    return uit


def main():
    out = {
        "bron": "live",
        "bijgewerkt": datetime.date.today().isoformat(),
        "tijd": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    }
    for sleutel, soort in SETS.items():
        out[sleutel] = [item(z) for z in haal_op(soort)]
    for m in out["moties"]:
        m["ministerie"] = GEEN_MINISTERIE
    out["ministeries"] = MINISTERIES + [GEEN_MINISTERIE]
    out["debatten"] = haal_debatten()
    out["resultaten"] = resultaten()
    with open("data/kamer.json", "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
