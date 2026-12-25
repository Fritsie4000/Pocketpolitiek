"""Rekent na of getallen in onze uitleg ook in de officiële stukken staan. Zonder AI.

Voor elke wet met uitleg: haal wetstekst, toelichting en wijzigingen op en zoek elk getal uit onze tekst daarin terug.
Schrijft data/controle.json: per wet "ok" of de getallen die een mens moet nakijken.
"""
import concurrent.futures, json, re, sys, unicodedata, urllib.parse
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from motietekst import API, DATA, lees, open_url

EEN = "nul een twee drie vier vijf zes zeven acht negen tien elf twaalf dertien veertien vijftien zestien zeventien achttien negentien".split()
TIEN = {20: "twintig", 30: "dertig", 40: "veertig", 50: "vijftig", 60: "zestig", 70: "zeventig", 80: "tachtig", 90: "negentig"}
WOORD = {w: n for n, w in enumerate(EEN)}
for t, w in TIEN.items():
    WOORD[w] = t
    for n in range(1, 10):
        WOORD[EEN[n] + ("en" if EEN[n][-1] != "e" else "ën") + w] = t + n
WOORD.update({"eenentwintig": 21, "honderd": 100, "duizend": 1000, "half": 0.5})


def getallen(t):
    return {x.replace(".", "") for x in re.findall(r"(?<![\w-])\d+(?:\.\d{3})*(?:,\d+)?", t)}


def alles(t):
    t = unicodedata.normalize("NFC", t)
    t = re.sub(r"(\d)[ \u00a0](?=\d{3}\b)", r"\1", t)
    uit = getallen(t)
    for w, n in WOORD.items():
        if re.search(rf"\b{w}(?:de|ste|e|maal)?\b", t, re.I):
            uit.add(str(n))
    return uit


def wet(k):
    q = urllib.parse.quote(f"$filter=Verwijderd eq false and Kamerstukdossier/any(d: d/Nummer eq {k}) and (Soort eq 'Voorstel van wet' or startswith(Soort,'Memorie van toelichting') or startswith(Soort,'Nota van wijziging') or startswith(Soort,'Gewijzigd voorstel') or startswith(Soort,'Amendement') or startswith(Soort,'Nota naar aanleiding'))&$select=Id,Soort,DocumentNummer&$top=60", safe="/?&=$(),':;+-")
    return " ".join(lees(d["Id"]) for d in json.loads(open_url(API + "Document?" + q))["value"])


def main():
    wetten = json.loads((DATA / "waarom.json").read_text(encoding="utf-8"))["wetten"]
    bestand = DATA / "controle.json"
    al = json.loads(bestand.read_text(encoding="utf-8")) if bestand.exists() else {}
    werk = {}
    for k, w in wetten.items():
        t = " ".join(w.get(x) or "" for x in "tuvjw")
        g = getallen(t)
        if g and al.get(k, {}).get("t") != t:
            werk[k] = (t, g)
        elif not g:
            al[k] = {"t": t, "g": 0, "mis": []}

    def doe(k):
        t, g = werk[k]
        bron = alles(wet(k))
        return {"t": t, "g": len(g), "mis": sorted(x for x in g if x not in bron)} if len(bron) > 5 else {"t": t, "g": len(g), "mis": sorted(g), "bron": "niet leesbaar"}

    with concurrent.futures.ThreadPoolExecutor(8) as pool:
        taken = {pool.submit(doe, k): k for k in werk}
        for f in concurrent.futures.as_completed(taken):
            try:
                al[taken[f]] = f.result()
            except Exception as e:
                print("niet gelukt:", taken[f], str(e)[:90])
    bestand.write_text(json.dumps(al, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    met = [k for k, x in al.items() if x["g"]]
    print(len(al), "wetten |", len(met), "met getallen |", sum(al[k]["g"] for k in met), "getallen |", sum(len(al[k]["mis"]) for k in met), "niet teruggevonden")
    for k in met:
        if al[k]["mis"]:
            print(k, al[k]["mis"], al[k].get("bron", ""), "|", wetten[k].get("t", ""), "|", " ".join(z for z in re.split(r"(?<=[.?!]) ", al[k].get("t","")) if any(m in z.replace(".", "") for m in al[k]["mis"]))[:300])


if __name__ == "__main__":
    main()
