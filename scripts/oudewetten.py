"""Oudere wetten voor de zoekfunctie: ingediend of in stemming vanaf 1 januari 2024, tot de start van ons archief (23 februari 2026).

data/oudewetten.json. Bron: open data van de Tweede Kamer (CC0) en de dossierpagina's van de Eerste Kamer.
De gewone titels staan in data/oudetitels.json. Zonder AI in dit script.
Draait hooguit eens per dag; `python scripts/oudewetten.py nu` dwingt het af.
"""
import collections, datetime, json, re, sys, time, urllib.parse
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import archief as A, eerstekamer as E

DATA = A.DATA
BESTAND = DATA / "oudewetten.json"
VAN, TOT = "2023-12-31T23:00:00Z", A.SINDS


def main():
    oud = json.loads(BESTAND.read_text(encoding="utf-8")) if BESTAND.exists() else {}
    vandaag = datetime.date.today()
    if oud.get("bijgewerkt") == vandaag.isoformat() and any("ek" in w for w in oud["wetten"]) and "nu" not in sys.argv:
        print("Oudere wetten: vandaag al bijgewerkt")
        return
    eerder = {w["k"]: w for w in oud.get("wetten", [])}
    titels = json.loads((DATA / "oudetitels.json").read_text(encoding="utf-8"))
    al = {str(w["dossier"]) for w in json.loads((DATA / "werk.json").read_text(encoding="utf-8"))["wetten"]}
    al |= {(x.get("k") or "").split("-")[0] for x in json.loads((DATA / "archief.json").read_text(encoding="utf-8"))["stukken"] if x["s"] == "wet"}
    wetten = "(Soort eq 'Wetgeving' or Soort eq 'Initiatiefwetgeving')"
    velden = "$select=Id,Nummer,Soort,Titel,Onderwerp,GestartOp&$expand=ZaakActor($select=ActorNaam,ActorFractie,Functie,Relatie),Kamerstukdossier($select=Nummer,Titel,Afgesloten)"
    zaken = {}
    for z in A.haal("Zaak", f"Verwijderd eq false and {wetten} and GestartOp ge {VAN} and GestartOp lt {TOT}", velden):
        if z["Kamerstukdossier"]:
            zaken[str(z["Kamerstukdossier"][0]["Nummer"])] = z
    besl = A.haal("Besluit", f"Verwijderd eq false and Agendapunt/Activiteit/Datum ge {VAN} and startswith(BesluitSoort,'Stemmen - ') and Zaak/any(z: z/Soort eq 'Wetgeving' or z/Soort eq 'Initiatiefwetgeving')",
                  "$select=Id,BesluitSoort,StemmingsSoort&$expand=Agendapunt($select=Id;$expand=Activiteit($select=Datum)),Zaak(" + velden.replace("&", ";") + "),Stemming($select=ActorNaam,ActorFractie,FractieGrootte,Soort)")
    stem = {}
    for b in sorted(besl, key=lambda b: b["Agendapunt"]["Activiteit"]["Datum"] or ""):
        voor, tegen, soort = {}, {}, b["BesluitSoort"]
        if not any(x in soort for x in ("aangenomen", "verworpen", "aannemen")):
            continue
        for s in b["Stemming"]:
            f, doel = s["ActorFractie"] or s["ActorNaam"], {"Voor": voor, "Tegen": tegen}.get(s["Soort"])
            if doel is not None and f:
                doel[f] = doel.get(f, 0) + 1 if b["StemmingsSoort"] == "Hoofdelijk" else s["FractieGrootte"]
        for z in b["Zaak"]:
            if z["Soort"] in ("Wetgeving", "Initiatiefwetgeving") and z["Kamerstukdossier"]:
                k = str(z["Kamerstukdossier"][0]["Nummer"])
                zaken.setdefault(k, z)
                x = {"d": b["Agendapunt"]["Activiteit"]["Datum"][:10], "u": "verworpen" if "verworpen" in soort else "aangenomen"}
                stem[k] = {**x, "z": True} if not voor and not tegen else {**x, "voor": voor, "tegen": tegen, "h": b["StemmingsSoort"] == "Hoofdelijk"}
    uit = []
    for k, z in zaken.items():
        if k in al:
            continue
        m = next((m for a in z["ZaakActor"] if a["Relatie"] in ("Indiener", "Medeindiener") for m in [A.van_functie(a["Functie"])] if m), None) or eerder.get(k, {}).get("m") or A.GEEN
        t = A.schoon(z["Onderwerp"] or z["Titel"])
        tt = titels.get(k, ["", ""])
        x = {"k": k, "n": z["Nummer"], "d": (z["GestartOp"] or "")[:10], "t": t, "m": m, "o": A.onderwerpen(tt[0] + ". " + t, "", m)}
        if tt[0]:
            x["tt"], x["uu"] = tt
        if z["Soort"] == "Initiatiefwetgeving":
            x["i"] = 1
        if k in stem:
            x["st"] = stem[k]
        elif z["Kamerstukdossier"][0].get("Afgesloten"):
            x["dicht"] = 1
        if eerder.get(k, {}).get("ek"):
            x["ek"] = eerder[k]["ek"]
        uit.append(x)
    uit.sort(key=lambda x: (x.get("st", {}).get("d") or x["d"], x["k"]), reverse=True)
    # Wat deed de Eerste Kamer? Een deel per keer, zodat we die site niet belasten.
    gelukt, begin = 0, time.time()
    for x in uit:
        if x.get("st", {}).get("u") != "aangenomen" or x.get("ek", {}).get("status") in ("aangenomen", "verworpen") or time.time() - begin > 240:
            continue
        try:
            link = x.get("ek", {}).get("link")
            if not link:
                r = re.search(r"/wetsvoorstel/" + x["k"] + r"[a-z0-9_]*", E.haal("/zoeken?" + urllib.parse.urlencode({"q": x["k"][:2] + "." + x["k"][2:]})))
                if not r:
                    continue
                link = r.group(0)
            s = lees(kaal(E.haal(link)), vandaag)
            x["ek"] = {"link": link, **(s or {})}
            gelukt += 1
            time.sleep(.4)
        except Exception as fout:
            print("Eerste Kamer:", x["k"], fout)
            if gelukt == 0:
                break
    BESTAND.write_text(json.dumps({"bron": "Open data Tweede Kamer (CC0)", "bijgewerkt": vandaag.isoformat(), "vanaf": "2024-01-01", "wetten": uit}, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print("Oudere wetten:", len(uit), collections.Counter(x.get("st", {}).get("u", "dicht" if "dicht" in x else "open") for x in uit), "| Eerste Kamer bijgewerkt:", gelukt, "| zonder titel:", [x["k"] for x in uit if "tt" not in x])


def lees(tekst, vandaag):
    a, b = tekst.find("Stand van zaken"), tekst.find("Kerngegevens")
    return (E.lees_status(tekst[a:b], vandaag) if 0 <= a < b else None) or E.lees_status(tekst, vandaag)


def kaal(h):
    import html
    h = re.sub(r"<(script|style)[\s\S]*?</\1>", " ", h)
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", h)))


if __name__ == "__main__":
    main()
