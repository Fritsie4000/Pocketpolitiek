"""Haalt recente Kamerstukken op uit het Open Data Portaal van de Tweede Kamer
(OData API, licentie CC0) en schrijft ze naar data/kamer.json."""
import datetime
import json
import urllib.parse
import urllib.request

BASE = "https://gegevensmagazijn.tweedekamer.nl/OData/v4/2.0/Zaak"
SETS = {"wetten": "Wetgeving", "brieven": "Brief regering", "moties": "Motie"}


def haal_op(soort):
    params = {
        "$filter": f"Soort eq '{soort}' and Verwijderd eq false",
        "$orderby": "GestartOp desc",
        "$top": "12",
    }
    url = BASE + "?" + urllib.parse.urlencode(params)
    with urllib.request.urlopen(url, timeout=60) as r:
        return json.load(r)["value"]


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
        "status_tekst": "Vrijgegeven door de Kamer",
        "link": "https://www.tweedekamer.nl/zoeken?qry=" + nummer,
    }


def main():
    out = {
        "bron": "live",
        "bijgewerkt": datetime.date.today().isoformat(),
        "debatten": [],
    }
    for sleutel, soort in SETS.items():
        out[sleutel] = [item(z) for z in haal_op(soort)]
    with open("data/kamer.json", "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
