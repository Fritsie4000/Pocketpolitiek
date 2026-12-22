"""Maakt data/zetels.json: fracties en Kamerleden. Bewust alleen naam, fractie en rol (geen geboortedatum, woonplaats e.d.)."""
import json, time, urllib.parse, urllib.request
from datetime import date
from pathlib import Path

BESTAND = Path(__file__).resolve().parent.parent / "data" / "zetels.json"
API = "https://gegevensmagazijn.tweedekamer.nl/OData/v4/2.0/FractieZetelPersoon"


def haal():
    vraag = {"$filter": "Verwijderd eq false and TotEnMet eq null", "$top": "250",
             "$select": "Functie", "$expand": "Persoon($select=Roepnaam,Voornamen,Tussenvoegsel,Achternaam,Verwijderd),FractieZetel($select=Id;$expand=Fractie($select=Afkorting,NaamNL,DatumInactief))"}
    url = API + "?" + urllib.parse.urlencode(vraag, quote_via=urllib.parse.quote)
    for poging in range(4):
        try:
            with urllib.request.urlopen(url, timeout=60) as r:
                return json.load(r)["value"]
        except Exception as fout:
            print("poging", poging + 1, fout)
            time.sleep(3 * (poging + 1))
    return []


def main():
    fracties = {}
    for z in haal():
        p, f = z.get("Persoon"), (z.get("FractieZetel") or {}).get("Fractie")
        if not p or not f or f.get("DatumInactief"):
            continue
        naam = " ".join(x for x in (p["Roepnaam"] or p["Voornamen"], p["Tussenvoegsel"], p["Achternaam"]) if x)
        fr = fracties.setdefault(f["Afkorting"], {"kort": f["Afkorting"], "naam": f["NaamNL"], "leden": []})
        fr["leden"].append({"naam": naam, "sorteer": p["Achternaam"], "voorzitter": z["Functie"] == "Fractievoorzitter"})
    totaal = sum(len(f["leden"]) for f in fracties.values())
    if not 140 <= totaal <= 150:  # onvolledig antwoord: oude data laten staan
        print("Onverwacht aantal leden:", totaal)
        return
    lijst = sorted(fracties.values(), key=lambda f: (-len(f["leden"]), f["naam"].lower()))
    for f in lijst:
        f["leden"].sort(key=lambda l: (not l["voorzitter"], l["sorteer"].lower()))
        for l in f["leden"]:
            del l["sorteer"]
    BESTAND.write_text(json.dumps({"bron": "Open data Tweede Kamer", "bijgewerkt": date.today().isoformat(), "fracties": lijst}, ensure_ascii=False, indent=1), encoding="utf-8")
    print(len(lijst), "fracties,", totaal, "leden")


if __name__ == "__main__":
    main()
