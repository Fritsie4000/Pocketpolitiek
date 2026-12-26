"""Is een wet na onze uitleg nog gewijzigd? Dan komt zij op de lijst 'open' en waarschuwt de app de lezer.
Een nota van wijziging of aangenomen amendement telt als wijziging. Nagelezen? Draai: python scripts/toets_uitleg.py gezien 37022 36713
Bij een nieuwe wet met uitleg geldt hetzelfde: eerst nalezen, dan als gezien melden. Ook staat hier de toets op de quiz."""
import json, os, re, sys, time, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor
B = "https://gegevensmagazijn.tweedekamer.nl/OData/v4/2.0/"
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data")
lees = lambda n: json.load(open(os.path.join(D, n), encoding="utf-8"))

def haal(p):
    for poging in range(4):
        try: return json.load(urllib.request.urlopen(B + urllib.parse.quote(p, safe="/?$=&(),':"), timeout=60))["value"]
        except Exception as e: fout = e; time.sleep(3 * (poging + 1))
    raise fout

def wijzigingen(k):
    m = re.match(r"(\d+)(?:-(.+))?$", k)
    if not m: return k, []
    f = f"Kamerstukdossier/any(d:d/Nummer eq {m[1]}" + (f" and d/Toevoeging eq '{m[2]}'" if m[2] else "") + ") and Verwijderd eq false"
    nota = haal(f"Document?$filter={f} and Soort eq 'Nota van wijziging'&$select=DocumentNummer&$top=250")
    am = haal(f"Zaak?$filter={f} and Soort eq 'Amendement'&$select=Nummer&$expand=Besluit($select=BesluitTekst)&$top=250")
    return k, sorted([x["DocumentNummer"] for x in nota] + [x["Nummer"] for x in am if any((b["BesluitTekst"] or "").startswith("Aangenomen") for b in x["Besluit"])])

uitleg = lees("waarom.json")["wetten"]; debat = lees("debatten.json")["debatten"]
fout = [q["s"] for w in lees("keuze.json")["weken"].values() for q in w.get("quiz", [])
        if not any(q["bron"] in (((debat if "debat" in q else uitleg).get(q.get("debat") or q.get("wet")) or {}).get(v) or "") for v in "vj")]
for s in fout: print("QUIZ: het antwoord staat niet meer op de pagina:", s)
try: oud = lees("nagelezen.json")
except FileNotFoundError: oud = {"gezien": {}, "open": []}
with ThreadPoolExecutor(6) as p: nu = dict(p.map(wijzigingen, uitleg))
gezien = oud["gezien"]
if sys.argv[1:2] == ["gezien"]:
    for k in (list(uitleg) if sys.argv[2:] == ["alles"] else sys.argv[2:]): gezien[k] = nu[k]
gezien = {k: v for k, v in gezien.items() if v}
nieuw = sorted(k for k, v in nu.items() if set(v) - set(gezien.get(k, [])))
json.dump({"uitleg": "Welke wijzigingen op een wet zijn verwerkt in onze uitleg. Open: nog na te lezen.", "gezien": gezien, "open": nieuw}, open(os.path.join(D, "nagelezen.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(len(nu), "uitleggen,", len(gezien), "met wijzigingen nagelezen, nog open:", nieuw or "geen")
sys.exit(1 if fout else 0)
