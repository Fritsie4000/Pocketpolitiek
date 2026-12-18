"""Haalt recente Kamerstukken op uit het Open Data Portaal van de Tweede Kamer
(OData API, licentie CC0) en schrijft ze naar data/kamer.json."""
import datetime
import json
import re
import urllib.parse
import urllib.request

BASE = "https://gegevensmagazijn.tweedekamer.nl/OData/v4/2.0/Zaak"
SETS = {"wetten": "Wetgeving", "brieven": "Brief regering", "moties": "Motie"}


def haal_op(soort):
    params = {
        "$filter": f"Soort eq '{soort}' and Verwijderd eq false",
        "$orderby": "GestartOp desc",
        "$top": "12",
        "$expand": "ZaakActor($select=ActorNaam,Functie,Relatie)",
    }
    url = BASE + "?" + urllib.parse.urlencode(params)
    with urllib.request.urlopen(url, timeout=60) as r:
        return json.load(r)["value"]


def ministerie(z):
    for a in z.get("ZaakActor") or []:
        functie = (a.get("Functie") or "").strip()
        if a.get("Relatie") == "Indiener" and re.match(r"^(minister|staatssecretaris)\s+van\s+", functie):
            naam = re.sub(r"^(minister|staatssecretaris)\s+van\s+", "", functie)
            return naam[:1].upper() + naam[1:]
    return "Kamerleden en overig"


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
        "$filter": f"contains(Soort,'debat') and Verwijderd eq false and Datum ge {vandaag}",
        "$orderby": "Datum asc",
        "$top": "12",
    }
    url = ACTIVITEIT + "?" + urllib.parse.urlencode(params)
    with urllib.request.urlopen(url, timeout=60) as r:
        rijen = json.load(r)["value"]
    out = []
    for z in rijen:
        nummer = z.get("Nummer") or ""
        out.append({
            "kamer": "TK",
            "nummer": nummer,
            "titel": ((z.get("Onderwerp") or "").strip() or z.get("Soort") or "")[:200],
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
    out["debatten"] = haal_debatten()
    with open("data/kamer.json", "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
