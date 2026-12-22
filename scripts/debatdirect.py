"""Maakt data/terugkijken.json met links naar Debat Direct (Tweede Kamer).

We bewaren alleen titel, datum, duur en link. Er wordt geen beeld gekopieerd.
Lukt een verzoek niet, dan blijft de bestaande data staan.
"""
import json, re, time, unicodedata, urllib.request
from datetime import date, timedelta
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "data"
BESTAND = DATA / "terugkijken.json"
API = "https://cdn.debatdirect.tweedekamer.nl/api/agenda/"
SITE = "https://debatdirect.tweedekamer.nl"
SOORTEN = {"Commissiedebat", "Plenair debat", "Wetgevingsoverleg", "Notaoverleg"}
STOP = set("de het een en van voor in op met over d dd cd tk 1e 2e inclusief onder voorbehoud tweeminutendebat debat voortzetting raad".split())


def woorden(tekst):
    t = unicodedata.normalize("NFKD", tekst.lower()).encode("ascii", "ignore").decode()
    t = re.sub(r"\((cd|omgezet)[^)]*\)", " ", t)
    return {w for w in re.findall(r"[a-z0-9]+", t) if w not in STOP}


def link(d):
    return f"{SITE}/{d['debateDate']}/{d['categoryIds'][0]}/{d['locationId']}/{d['slug']}"


def zoek(titel, debatten):
    """Beste treffer op dezelfde dag; None als het niet duidelijk genoeg is."""
    a = woorden(titel)
    beste, score = None, 0
    for d in sorted(debatten, key=lambda x: x["slug"][-5:]):
        b = woorden(d["name"])
        if not a or not b:
            continue
        s = len(a & b) / len(a | b)
        if titel.lower().startswith("tweeminutendebat") != (d["debateType"] == "Plenair debat"):
            s -= 0.05
        if s > score:
            beste, score = d, s
    return beste if score >= 0.5 else None


def agenda(dag):
    for poging in range(3):
        try:
            verzoek = urllib.request.Request(API + dag, headers={"User-Agent": "PocketPolitiek/1.0 (pocketpolitiek.nl)"})
            with urllib.request.urlopen(verzoek, timeout=30) as r:
                lijst = json.load(r).get("debates") or []
            return [d for d in lijst if d.get("debateType") in SOORTEN and d.get("endedAt")
                    and d.get("categoryIds") and d.get("locationId") and d.get("slug")]
        except Exception as fout:
            print("Debat Direct", dag, fout)
            time.sleep(2 * (poging + 1))
    return None


def main():
    oud = json.loads(BESTAND.read_text(encoding="utf-8")) if BESTAND.exists() else {"debatten": [], "links": {}}
    vandaag = date.today()
    cache, recent, gelukt = {}, [], False
    for n in range(21):
        dag = (vandaag - timedelta(days=n)).isoformat()
        cache[dag] = agenda(dag)
        if cache[dag] is None:
            if n == 0:
                break
            continue
        gelukt = True
        for d in cache[dag]:
            recent.append({"titel": d["name"], "datum": dag, "soort": d["debateType"], "duur": d.get("duration", ""),
                           "categorie": d["categoryIds"][0], "start": d.get("startedAt", ""), "link": link(d)})
    links = dict(oud.get("links", {}))
    if gelukt:
        onderwerpen = json.loads((DATA / "onderwerpen.json").read_text(encoding="utf-8"))["onderwerpen"]
        for o in onderwerpen:
            for i in o["items"]:
                dag = (i.get("datum") or "")[:10]
                if i["type"] != "debat" or not dag or dag >= vandaag.isoformat() or i["nummer"] in links:
                    continue
                if "stemmingen" in i["titel_officieel"].lower():
                    continue
                if dag not in cache:
                    cache[dag] = agenda(dag)
                treffer = zoek(i["titel_officieel"], cache[dag] or [])
                if treffer:
                    links[i["nummer"]] = link(treffer)
    recent.sort(key=lambda d: d["start"] or d["datum"], reverse=True)
    uit = {"bron": "Debat Direct, Tweede Kamer", "bijgewerkt": vandaag.isoformat(),
           "debatten": recent[:80] or oud["debatten"], "links": links}
    BESTAND.write_text(json.dumps(uit, ensure_ascii=False, indent=1), encoding="utf-8")
    print(len(uit["debatten"]), "debatten,", len(links), "links")


if __name__ == "__main__":
    main()
