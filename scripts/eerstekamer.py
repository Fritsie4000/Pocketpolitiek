"""Werkt de status per wet in data/eerstekamer.json bij vanaf de openbare dossierpagina's van eerstekamer.nl.

Alleen wetten die nog niet zijn afgerond worden opgehaald. Is iets niet duidelijk te lezen, dan blijft de oude tekst staan.
"""
import datetime, html, json, re, time, urllib.parse, urllib.request
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "data"
BESTAND = DATA / "eerstekamer.json"
SITE = "https://www.eerstekamer.nl"
MAAND = "januari februari maart april mei juni juli augustus september oktober november december".split()
DATUM = r"(\d{1,2}) (" + "|".join(MAAND) + r") (20\d\d)"


def haal(pad):
    v = urllib.request.Request(SITE + pad, headers={"User-Agent": "PocketPolitiek/1.0 (pocketpolitiek.nl)"})
    with urllib.request.urlopen(v, timeout=30) as r:
        return r.read().decode("utf-8", "replace")


def iso(m):
    return datetime.date(int(m[2]), MAAND.index(m[1]) + 1, int(m[0]))


def lees_status(tekst, vandaag):
    """Geeft {status, datum} of {status, volgende}, of None als het niet te bepalen is."""
    m = re.search(r"Eerste Kamer heeft het (?:wets)?voorstel\b[^.]{0,200}?\bop " + DATUM + r"[^.]{0,250}?\b(aangenomen|hamerstuk afgedaan|verworpen)", tekst) \
        or re.search(r"Eerste Kamer heeft [^.]{0,120}?\bop " + DATUM + r" [^.]{0,120}?voorstel[^.]{0,120}?\b(aangenomen|hamerstuk afgedaan|verworpen)", tekst)
    if m:
        if iso(m.groups()[:3]) > vandaag:  # nog gepland, dus nog niet besloten
            return {"status": "bezig", "volgende": "Besluit gepland op " + " ".join(m.groups()[:3])}
        return {"status": "verworpen" if m[4] == "verworpen" else "aangenomen", "datum": iso(m.groups()[:3]).isoformat()}
    for zin in re.split(r"(?<=[a-z)])\. ", tekst):
        if ("Eerste Kamer heeft het voorstel" in zin or "Eerste Kamer heeft het voorstel is" in zin or "als hamerstuk afgedaan" in zin) and "Tweede Kamer" not in zin.split("Eerste Kamer")[0]:
            m = re.search(DATUM, zin)
            if m and re.search(r"aangenomen|hamerstuk afgedaan", zin):
                return {"status": "aangenomen", "datum": iso(m.groups()).isoformat()}
            if m and "verworpen" in zin:
                return {"status": "verworpen", "datum": iso(m.groups()).isoformat()}
    m = re.search(r"plenaire behandeling in de Eerste Kamer is voorzien voor " + DATUM, tekst)
    if m and iso(m.groups()) >= vandaag:
        return {"status": "bezig", "volgende": "Debat gepland op " + " ".join(m.groups())}
    for zin in re.split(r"(?<=[a-z0-9)])\. ", tekst):
        if "commissie" not in zin.lower() and "inbreng" not in zin.lower():
            continue
        for g in re.findall(DATUM, zin):
            if iso(g) >= vandaag:
                if "procedure" in zin:
                    return {"status": "bezig", "volgende": "De commissie bespreekt de aanpak op " + " ".join(g)}
                if "inbreng" in zin.lower():
                    return {"status": "bezig", "volgende": "De commissie levert vragen aan op " + " ".join(g)}
    if "wacht op de nota naar aanleiding" in tekst:
        return {"status": "bezig", "volgende": "De commissie wacht op antwoord van de minister"}
    return None


def lees_ingang(tekst):
    """Wanneer gaat de wet in? Alleen als het er duidelijk staat."""
    i = tekst.lower().find("inwerkingtreding")
    deel = tekst[i:i + 700] if i >= 0 else ""
    m = re.search(r"[Mm]et ingang van " + DATUM, deel)
    if m:
        return " ".join(m.groups())
    if "koninklijk besluit" in deel:
        return "De regering bepaalt de datum"
    return None


def main():
    uit = json.loads(BESTAND.read_text(encoding="utf-8"))
    vandaag, gelukt = datetime.date.today(), 0
    for w in json.loads((DATA / "werk.json").read_text(encoding="utf-8"))["wetten"]:
        nr = str(w["dossier"])
        rij = uit["wetten"].get(nr, {})
        if not w["dossier"] or rij.get("status") in ("aangenomen", "verworpen"):
            continue
        try:
            if "link" not in rij:
                zoek = haal("/zoeken?" + urllib.parse.urlencode({"q": nr[:2] + "." + nr[2:]}))
                m = re.search(r"/wetsvoorstel/" + nr + r"[a-z0-9_]*", zoek)
                if not m:
                    continue
                rij = {"link": SITE + m[0], "status": "bezig", "volgende": "Nog geen datum bekend"}
            bron = haal(rij["link"].replace(SITE, ""))
        except Exception as fout:
            print(nr, fout)
            continue
        tekst = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", bron)))
        # Na publicatie van een wet ziet de pagina er anders uit; dan lezen we de hele tekst.
        a, b = tekst.find("Stand van zaken"), tekst.find("Kerngegevens")
        nieuw = (lees_status(tekst[a:b], vandaag) if 0 <= a < b else None) or lees_status(tekst, vandaag)
        if nieuw:
            if nieuw["status"] != "bezig":
                rij.pop("volgende", None)
                if nieuw["status"] == "aangenomen":
                    rij.setdefault("ingang", lees_ingang(tekst) or "Zie de Eerste Kamer voor de ingangsdatum")
            rij.update(nieuw)
        uit["wetten"][nr] = rij
        i = tekst.find("Eerste Kamer heeft")
        print(nr, rij.get("status"), rij.get("datum") or rij.get("volgende"), "|", rij.get("ingang", ""), "" if rij.get("datum") else "| " + tekst[max(0, i - 20):i + 160])
        gelukt += 1
        time.sleep(1)
    if gelukt:
        uit["bijgewerkt"] = vandaag.isoformat()
    BESTAND.write_text(json.dumps(uit, ensure_ascii=False, indent=1), encoding="utf-8")
    print(gelukt, "wetten bijgewerkt")


if __name__ == "__main__":
    main()
