"""Maakt een zoekregister van de volledige tekst van Kamerbrieven en van de toelichting bij wetten.

data/zoek/<maand>/<letter>.json: {woord: "a.3.1c"}, de nummers (base 36, oplopend verschil) van de stukken met dat woord.
data/zoek/register.json: per maand de lijst met stukken. De teksten zelf bewaren we niet, daar linken we naar.
Een afgesloten maand verandert niet meer. Zo haalt de browser alleen kleine stukjes op en blijft de site gratis en snel.
Zonder AI. Nodig: pdftotext (pakket poppler-utils).
"""
import collections, concurrent.futures, json, re, sys, time, unicodedata, urllib.parse
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from motietekst import API, DATA, lees, open_url

MAP = DATA / "zoek"
MAX = int(sys.argv[1]) if len(sys.argv) > 1 else 400  # per keer, zodat een run nooit te lang duurt
STOP = set("de het een en of in op van voor met te over aan bij naar om er is die dat dit deze den der des als ook niet door uit tot zijn wordt worden heeft hebben kan kunnen zal zullen ik ik u uw wij we ze zij hij mijn onze nog wel geen meer dan maar om was waren hun hierbij hiermee kst issn vergaderjaar tweede kamer staten generaal".split())
C = "0123456789abcdefghijklmnopqrstuvwxyz"


def b36(n):
    s = ""
    while True:
        n, r = divmod(n, 36)
        s = C[r] + s
        if not n:
            return s


def woorden(t):
    t = re.sub(r"(\w)-\n\s*([a-z])", r"\1\2", t)
    t = unicodedata.normalize("NFD", t).encode("ascii", "ignore").decode().lower()
    return {w for w in re.findall(r"[a-z0-9]+", t) if 2 < len(w) < 30 and w not in STOP and not re.fullmatch(r"\d{1,3}|0\d+|\d{9,}", w)}


def uitpakken(s):
    n, uit = 0, []
    for x in s.split("."):
        n += int(x, 36)
        uit.append(n)
    return uit


def inpakken(l):
    vorige, uit = 0, []
    for n in sorted(l):
        uit.append(b36(n - vorige))
        vorige = n
    return ".".join(uit)


def main():
    MAP.mkdir(exist_ok=True)
    regb = MAP / "register.json"
    register = json.loads(regb.read_text(encoding="utf-8")) if regb.exists() else {}
    al = {n for l in register.values() for n in l}
    stukken = [(x["n"], x["d"], "Brief regering") for x in json.loads((DATA / "brieven.json").read_text(encoding="utf-8"))["stukken"]]
    stukken += [(x["n"], x["d"], "Memorie van toelichting") for x in json.loads((DATA / "archief.json").read_text(encoding="utf-8"))["stukken"] if x["s"] in ("wet", "verdrag", "nota")]
    nieuw = sorted((x for x in stukken if x[0] not in al), key=lambda x: x[1], reverse=True)[:MAX]
    soort = {n: s for n, _, s in nieuw}
    docs = {}
    for i in range(0, len(nieuw), 15):
        f = " or ".join(f"Nummer eq '{n}'" for n, _, _ in nieuw[i:i + 15])
        q = urllib.parse.quote(f"$filter={f}&$select=Nummer&$expand=Document($select=Id,Soort,Datum,ContentLength)", safe="/?&=$(),':;+-")
        for z in json.loads(open_url(API + "Zaak?" + q))["value"]:
            s = soort[z["Nummer"]]
            d = [x for x in z["Document"] if (x["Soort"] or "").startswith(s)] or ([x for x in z["Document"] if "nitiatiefnota" in (x["Soort"] or "")] if s[0] == "M" else [])
            docs[z["Nummer"]] = [x["Id"] for x in d[:3]]

    def haal(n):
        return set().union(*[woorden(lees(d)) for d in docs[n]]) if docs.get(n) else set()

    klaar, fout, begin = {}, 0, time.time()
    with concurrent.futures.ThreadPoolExecutor(8) as pool:
        taken = {pool.submit(haal, n): n for n, _, _ in nieuw}
        for t in concurrent.futures.as_completed(taken):
            try:
                klaar[taken[t]] = t.result()
            except Exception as e:
                fout += 1
                print("niet gelukt:", taken[t], str(e)[:80])
            if len(klaar) % 200 == 0:
                print(len(klaar), "klaar na", round(time.time() - begin), "s", flush=True)
    maanden = collections.defaultdict(list)
    for n, d, _ in nieuw:
        if n in klaar:
            maanden[d[:7]].append(n)
    for maand, l in maanden.items():
        lijst = register.setdefault(maand, [])
        delen = collections.defaultdict(lambda: collections.defaultdict(list))
        for b in (MAP / maand).glob("*.json"):
            for w, s in json.loads(b.read_text(encoding="utf-8")).items():
                delen[b.stem][w] = uitpakken(s)
        for n in l:
            nr = len(lijst)
            lijst.append(n)
            for w in klaar[n]:
                delen[w[0]][w].append(nr)
        (MAP / maand).mkdir(exist_ok=True)
        for letter, ww in delen.items():
            (MAP / maand / f"{letter}.json").write_text(json.dumps({w: inpakken(ww[w]) for w in sorted(ww)}, separators=(",", ":")), encoding="utf-8")
    regb.write_text(json.dumps(register, separators=(",", ":")), encoding="utf-8")
    print(f"Doorzoekbaar: {sum(map(len, register.values()))} van {len(stukken)} stukken, nieuw {len(klaar)}, mislukt {fout}")


if __name__ == "__main__":
    main()
