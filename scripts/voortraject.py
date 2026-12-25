"""Wat gebeurde er met een wet voordat de Tweede Kamer hem kreeg?

data/voortraject.json: {dossier: {...}} met alleen wat letterlijk in de officiele stukken staat:
  c  internetconsultatie: ["2025-07-14", "2025-08-24"] | true (wel gehouden, data niet zeker) | false (van afgezien)
  g  datum waarop advies is gevraagd aan de Raad van State
  r  datum van het advies van de Raad van State
  o  oordeel: geen | opmerkingen | bezwaren | ernstig (de vaste slotzinnen van de Raad van State)
  i  datum waarop het voorstel bij de Tweede Kamer is ingediend (datum op het stuk zelf, niet van de registratie)
  d  documentnummer van het advies
  t  documentnummer van de memorie van toelichting
Weten we iets niet zeker, dan staat het er niet in. Zonder AI. Bron: open data Tweede Kamer (CC0).
"""
import json, re, sys, urllib.parse
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from motietekst import API, DATA, lees, open_url

BESTAND = DATA / "voortraject.json"
MND = "januari februari maart april mei juni juli augustus september oktober november december".split()
M = "(" + "|".join(MND) + ")"
D = r"(\d{1,2}) ?" + M + r",? ?(20\d\d)"
WD = r"(?:(?:maan|dins|woens|donder|vrij|zater|zon)dag )?"
PERIODE = re.compile(WD + r"(\d{1,2}) ?" + M + r"?,? ?(20\d\d)? ?(?:tot en met|t/m|tot met|tot|en) " + WD + r"(\d{1,2}) ?" + M + r",? ?(20\d\d)", re.I)


def iso(d, m, j):
    try:
        return date(int(j), MND.index(m.lower()) + 1, int(d)).isoformat()
    except ValueError:
        return None


def glad(t):
    t = re.sub(r"\s+", " ", t)
    t = re.sub(r"(\w)- (?!en |of |tot )(?=[a-z])", r"\1", t)
    return re.sub(r"\s*Tweede Kamer, vergaderjaar \d{4}.\d{4}, [\d ]+(?:\([^)]*\))?, nr\. \d+ \d+ ?", " ", t)


def raad(t, ingediend, stuk, initiatief):
    """Data en oordeel uit het advies van de Raad van State."""
    t, r = glad(t), {}
    m = re.search(r"Raad van State(?: van het Koninkrijk)?,? (?:d\.d\.|van|gedateerd) " + D, t[:2500]) or re.search(r"(?:[Dd]it|[Hh]et) advies[^.]{0,40}?ge ?dateerd (?:op )?" + D, t)
    if m:
        r["r"] = iso(*m.groups()[:3])
    m = re.search(r"(?:[Kk]abinetsmissive|[Mm]ededeling van de [Dd]irecteur van Uw [Kk]abinet) van " + D, t)
    if m:
        r["g"] = iso(*m.groups()[:3])
    # Klopt de volgorde niet, dan staat er een fout in het stuk of lezen we het verkeerd: dan liever niets.
    a = r.get("r")
    if a and (a > stuk or (initiatief and a < ingediend) or (not initiatief and a > ingediend) or date.fromisoformat(ingediend).year - int(a[:4]) > 6):
        r.pop("r")
    if "r" not in r or (r.get("g") and r["g"] > r["r"]):
        if r.get("g"):
            r.pop("g")
            r.pop("r", None)
    s = [z for z in re.findall(r"De Afdeling[^.]{0,60}(?:heeft|geeft)[^.]{0,90}(?:opmerking|bezwa)[^.]{0,160}adviseert[^.]*\.", t)]
    if s:
        z = s[-1]
        r["o"] = "geen" if re.search(r"heeft geen (?:inhoudelijke )?opmerking", z) else "ernstig" if "ernstige bezwa" in z else "bezwaren" if re.search(r"bezwa(?:ar|ren)", z) and " niet " in z else "opmerkingen" if re.search(r"opmerking", z) and "rekening" in z else ""
        if not r["o"]:
            r.pop("o")
    return r


CONS = r"(?:openbare |algemene |publieke |brede )*internet ?consultatie"
NIET = re.compile(r"(?:afgezien van|achterwege|geen|niet|zonder)[^.,;]{0,70}?" + CONS + r"|" + CONS + r"[^.,;]{0,60}?(?:afgezien|achterwege|\bniet\b)", re.I)
ANDER = re.compile(r"\bbesluit|amvb|algemene maatregel|ministeri[eë]le regeling|contourennota|onderdeel|onderdelen|maatregelen|aanpassing fiscale|voorgestelde (?:aanpassing|teruggaaf|maatregel)|eerste (?:concept)?versie|sierteelt|grondslagen|novelle|tweede (?:internet)?consultatie|naar verwachting|voornemen", re.I)


def consultatie(t, voor):
    """Was er een internetconsultatie over dit wetsvoorstel? Alleen als een zin het met zoveel woorden zegt."""
    t = glad(t)
    zinnen = [z for z in re.split(r"(?<=[a-z\)0-9’]\.) (?=[A-Z‘])", t) if len(z) < 900]
    rond = [z for z in zinnen if re.search(r"internet ?consultatie|internet geconsulteerd|openbaar geconsulteerd|openbare consultatie", z, re.I)]
    per, wel, niet = set(), False, False
    for z in rond:
        kern = re.sub(r"https?://\S+", "", z)
        over = re.search(r"voorstel|consultatie (?:liep|heeft|vond|is|was)", kern, re.I)
        if NIET.search(kern) and not PERIODE.search(kern):
            # Alleen een harde "nee" telt als nee. Een andere ontkenning (geen reacties, niet openbaar) zegt niets.
            if re.search(r"reactie|opmerking|openbaar gemaakt|aangepast|gewijzigd|opgenomen|strikt genomen|informele|eerste|na internetconsultatie|verplicht|naar aanleiding", kern, re.I):
                continue
            niet = True
            continue
        if ANDER.search(kern) or not over:
            continue
        for m in PERIODE.finditer(kern):
            d1, m1, j1, d2, m2, j2 = m.groups()
            m1 = m1 or m2
            j1 = j1 or (str(int(j2) - 1) if MND.index(m1.lower()) > MND.index(m2.lower()) else j2)
            a, b = iso(d1, m1, j1), iso(d2, m2, j2)
            if a and b and 6 <= (date.fromisoformat(b) - date.fromisoformat(a)).days <= 200 and b <= voor and int(voor[:4]) - int(a[:4]) <= 6:
                per.add((a, b))
        if re.search(r"(?:dit|het|onderhavige?|ontwerp|concept)[ -]?(?:concept|ontwerp)?-?(?:wets)?voorstel[^.]{0,140}(?:opengesta|open gesta|opengesteld|geconsulteerd|consultatie (?:gegeven|geweest|aangeboden|gepubliceerd|voorgelegd|geplaatst|gebracht)|voor (?:openbare )?internetconsultatie|in (?:openbare )?(?:internet)?consultatie|geplaatst op|ter (?:internet)?consultatie)", kern, re.I) or re.search(r"internetconsultatie (?:over|voor|van|met betrekking tot) (?:dit|het) (?:concept|ontwerp)?-?(?:wets)?voorstel", kern, re.I):
            wel = True
    if len(per) == 1:
        return list(per.pop())
    if niet and (per or wel):
        return None
    if per or wel:
        return True
    return False if niet else None


def wetten():
    uit = {}
    for w in json.loads((DATA / "archief.json").read_text(encoding="utf-8"))["stukken"]:
        if w["s"] == "wet" and w.get("k"):
            uit[str(w["k"])] = w["d"]
    for w in json.loads((DATA / "oudewetten.json").read_text(encoding="utf-8"))["wetten"]:
        uit.setdefault(str(w["k"]), w["d"])
    for w in json.loads((DATA / "werk.json").read_text(encoding="utf-8"))["wetten"]:
        if w.get("dossier"):
            uit.setdefault(str(w["dossier"]), w["ingediend"])
    return uit


def stukken(k):
    m = re.match(r"(\d+)(?:-(.+))?$", k)
    f = f"k/Nummer eq {m[1]}" + (f" and k/Toevoeging eq '{m[2]}'" if m[2] else "")
    q = urllib.parse.urlencode({"$filter": f"Verwijderd eq false and Kamerstukdossier/any(k:{f}) and (contains(Soort,'Raad van State') or contains(Soort,'emorie van toelichting') or Soort eq 'Voorstel van wet' or Soort eq 'Geleidende brief' or Soort eq 'Koninklijke boodschap')", "$select": "Id,Soort,Datum,Volgnummer,DocumentNummer", "$orderby": "Datum,Volgnummer"}, quote_via=urllib.parse.quote)
    return json.loads(open_url(API + "Document?" + q))["value"]


def bouw(k, al=None, lezer=None):
    lezer, uit, l = lezer or (lambda x: lees(x["Id"])), dict(al or {}), stukken(k)
    if not l:
        return uit
    ingediend = l[0]["Datum"][:10]
    uit["i"] = ingediend
    adv = next((x for x in l if "Raad van State" in x["Soort"]), None)
    mvt = next((x for x in l if "toelichting" in x["Soort"]), None)
    if adv and "d" not in uit:
        uit.update(raad(lezer(adv), ingediend, adv["Datum"][:10], "initiatiefnemer" in adv["Soort"]))
        uit["d"] = adv["DocumentNummer"]
    if mvt and "t" not in uit:
        c = consultatie(lezer(mvt), uit.get("r") if uit.get("r", "9") < mvt["Datum"][:10] else mvt["Datum"][:10])
        if c is not None:
            uit["c"] = c
        uit["t"] = mvt["DocumentNummer"]
    return uit


def main():
    oud = json.loads(BESTAND.read_text(encoding="utf-8"))["wetten"] if BESTAND.exists() else {}
    alle = wetten()
    doen = [k for k in alle if not {"d", "t", "i"} <= set(oud.get(k, {}))]

    def veilig(k):
        try:
            return k, bouw(k, oud.get(k))
        except Exception as e:
            print("overgeslagen", k, e)
            return k, oud.get(k, {})
    with ThreadPoolExecutor(6) as p:
        oud.update(dict(p.map(veilig, doen)))
    oud = {k: oud[k] for k in sorted(oud) if k in alle and oud[k]}
    BESTAND.write_text(json.dumps({"bron": "Open data Tweede Kamer (CC0)", "wetten": oud}, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(len(oud), "wetten,", sum("r" in v for v in oud.values()), "met adviesdatum,", sum("o" in v for v in oud.values()), "met oordeel,", sum(isinstance(v.get("c"), list) for v in oud.values()), "met consultatiedata,", sum(v.get("c") is True for v in oud.values()), "zonder data,", sum(v.get("c") is False for v in oud.values()), "afgezien")


if __name__ == "__main__":
    main()
