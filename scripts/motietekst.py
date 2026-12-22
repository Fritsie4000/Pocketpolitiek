"""Haalt de volledige tekst van alle moties op, zodat je erin kunt zoeken.

data/motieteksten.json: {nummer van de motie: tekst}. Alleen moties die er nog niet in staan worden opgehaald.
Bron: de officiele pdf van de Tweede Kamer (CC0). Zonder AI, de tekst blijft letterlijk.
Nodig: pdftotext (pakket poppler-utils), voor pdf's.
"""
import concurrent.futures, html, io, json, re, subprocess, tempfile, time, urllib.parse, urllib.request, zipfile
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "data"
API = "https://gegevensmagazijn.tweedekamer.nl/OData/v4/2.0/"
BESTAND = DATA / "motieteksten.json"


def open_url(url, pogingen=5):
    for poging in range(pogingen):
        try:
            with urllib.request.urlopen(url, timeout=90) as r:
                return r.read()
        except Exception:
            if poging == pogingen - 1:
                raise
            time.sleep(4 * (poging + 1))


def schoon(t):
    t = re.sub(r"(\w)-\n\s*([a-z])", r"\1\2", t)  # afgebroken woorden
    t = re.sub(r"\s+", " ", t.replace("\f", " "))
    m = re.search(r"De Kamer,? ?gehoord (?:de )?(?:beraadslaging|overleg)[^,]*,", t)
    t = t[m.end():] if m else t
    t = re.sub(r"en gaat over tot de orde van de dag.*$", "", t)
    t = re.sub(r"kst-\S+ ISSN.*?nr\. ?\d+ ?\d*", " ", t)
    return re.sub(r"\s+", " ", t).strip(" ,.;")


def lees(doc):
    """Ruwe tekst van een officieel document, pdf of Word."""
    ruw = open_url(f"{API}Document({doc})/resource")
    if ruw[:2] == b"PK":
        x = zipfile.ZipFile(io.BytesIO(ruw)).read("word/document.xml").decode("utf-8")
        x = re.sub(r"<w:(?:tab|br)[^>]*/>", " ", x.replace("</w:p>", "\n"))
        return html.unescape(re.sub(r"<[^>]+>", "", x))
    if ruw[:4] != b"%PDF":
        raise ValueError("onbekend soort bestand")
    with tempfile.NamedTemporaryFile(suffix=".pdf") as f:
        f.write(ruw)
        f.flush()
        return subprocess.run(["pdftotext", "-enc", "UTF-8", f.name, "-"], capture_output=True, text=True, check=True).stdout


def tekst(doc):
    return schoon(lees(doc))


def main():
    teksten = json.loads(BESTAND.read_text(encoding="utf-8")) if BESTAND.exists() else {}
    nummers = [x["n"] for x in json.loads((DATA / "moties.json").read_text(encoding="utf-8"))["stukken"]]
    nieuw = [n for n in nummers if n not in teksten]
    docs = {}
    for i in range(0, len(nieuw), 20):
        f = " or ".join(f"Nummer eq '{n}'" for n in nieuw[i:i + 20])
        q = urllib.parse.quote(f"$filter={f}&$select=Nummer&$expand=Document($select=Id,Soort,Datum)", safe="/?&=$(),':;+-")
        for z in json.loads(open_url(API + "Zaak?" + q))["value"]:
            d = [x for x in z["Document"] if "otie" in (x["Soort"] or "")]
            if d:
                docs[z["Nummer"]] = max(d, key=lambda x: x["Datum"] or "")["Id"]
    fout = 0
    with concurrent.futures.ThreadPoolExecutor(6) as pool:
        taken = {pool.submit(tekst, d): n for n, d in docs.items()}
        for t in concurrent.futures.as_completed(taken):
            try:
                if len(t.result()) > 40:
                    teksten[taken[t]] = t.result()
            except Exception as e:
                fout += 1
                print("niet gelukt:", taken[t], e)
    BESTAND.write_text(json.dumps({n: teksten[n] for n in nummers if n in teksten}, ensure_ascii=False, indent=0), encoding="utf-8")
    print(f"Moties: {len(nummers)}, met tekst: {sum(n in teksten for n in nummers)}, nieuw: {len(nieuw)}, mislukt: {fout}")


if __name__ == "__main__":
    main()
