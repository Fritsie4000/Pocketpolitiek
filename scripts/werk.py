"""Maakt data/werk.json: wat heeft de Kamer gedaan sinds de start van het kabinet-Jetten (23 februari 2026)?

Per aangenomen wetsvoorstel: wanneer ingediend, hoeveel wijzigingsvoorstellen (amendementen)
Kamerleden deden en hoeveel daarvan zijn aangenomen. Koppeling loopt via het stemmingsbesluit zelf.
"""
import datetime, json, time, urllib.parse, urllib.request
from pathlib import Path

BESTAND = Path(__file__).resolve().parent.parent / "data" / "werk.json"
API = "https://gegevensmagazijn.tweedekamer.nl/OData/v4/2.0/"
SINDS = "2026-02-22T23:00:00Z"  # start van het kabinet-Jetten
BEGIN = "2026-02-23"
DEBAT = "(startswith(Soort,'Plenair debat') or Soort eq 'Commissiedebat' or Soort eq 'Wetgevingsoverleg' or Soort eq 'Notaoverleg')"


def haal(entiteit, **q):
    url = API + entiteit + "?" + urllib.parse.urlencode({"$" + k: v for k, v in q.items()}, quote_via=urllib.parse.quote)
    for poging in range(4):
        try:
            with urllib.request.urlopen(url, timeout=90) as r:
                return json.load(r)
        except Exception as fout:
            if poging == 3:
                raise
            print("opnieuw:", fout)
            time.sleep(3 * (poging + 1))


def tel_amendementen(dossier):
    rijen, skip = [], 0
    while True:
        blok = haal("Zaak", filter=f"Soort eq 'Amendement' and Verwijderd eq false and Kamerstukdossier/any(d: d/Id eq {dossier})",
                    select="Nummer", expand="Besluit($select=BesluitSoort)", orderby="Nummer", top="250", skip=str(skip))["value"]
        rijen += blok
        if len(blok) < 250:
            break
        skip += 250
    over = sum(any((b["BesluitSoort"] or "") in ("Stemmen - aangenomen", "Stemmen - zonder stemming aannemen") for b in z["Besluit"]) for z in rijen)
    return len(rijen), over


def main():
    wetten = {}
    for soort in ("Wetgeving", "Initiatiefwetgeving"):
        rijen = haal("Besluit", filter=f"(BesluitSoort eq 'Stemmen - aangenomen' or BesluitSoort eq 'Stemmen - zonder stemming aannemen') and Verwijderd eq false and Agendapunt/Activiteit/Datum ge {SINDS} and Zaak/any(z: z/Soort eq '{soort}')",
                     expand="Zaak($expand=Kamerstukdossier),Agendapunt($select=Id;$expand=Activiteit($select=Datum))", top="250")["value"]
        for b in rijen:
            act = b["Agendapunt"]["Activiteit"]
            act = act[0] if isinstance(act, list) else act
            for z in b["Zaak"]:
                if z["Soort"] == soort:
                    wetten[z["Nummer"]] = (z, act["Datum"][:10], b["BesluitTekst"] or "")
    lijst = []
    for nummer, (z, datum, tekst) in wetten.items():
        d = (z["Kamerstukdossier"] or [{}])[0]
        voor, over = tel_amendementen(d["Id"]) if d.get("Id") else (0, 0)
        lijst.append({"nummer": nummer, "titel": z["Titel"].strip(), "ingediend": (z["GestartOp"] or "")[:10], "aangenomen": datum,
                      "dossier": d.get("Nummer"), "wijzigingen_voorgesteld": voor, "wijzigingen_aangenomen": over, "initiatief": z["Soort"] == "Initiatiefwetgeving"})
    lijst.sort(key=lambda w: (w["aangenomen"], w["nummer"]), reverse=True)
    if not lijst:
        print("Geen wetten gevonden, oude data blijft staan")
        return
    debatten = haal("Activiteit", filter=f"Datum ge {SINDS} and Verwijderd eq false and Status eq 'Uitgevoerd' and {DEBAT}", count="true", top="1")["@odata.count"]
    BESTAND.write_text(json.dumps({"bron": "Open data Tweede Kamer", "bijgewerkt": datetime.date.today().isoformat(), "sinds": BEGIN,
                                   "debatten": debatten, "wetten": lijst}, ensure_ascii=False, indent=1), encoding="utf-8")
    print(len(lijst), "wetten,", debatten, "debatten")


if __name__ == "__main__":
    main()
