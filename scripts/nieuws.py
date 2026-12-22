"""Haalt koppen op uit gratis RSS-feeds en schrijft data/nieuws.json.

Alleen titel, datum, bron en link worden bewaard. Geen artikeltekst.
Bronvermelding staat bij elke kop; links gaan naar de bron.
"""
import json, re, sys, time, urllib.request, xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path

FEEDS = [
    {"bron": "NOS", "url": "https://feeds.nos.nl/nosnieuwsalgemeen"},
    {"bron": "NU.nl", "url": "https://www.nu.nl/rss"},
    {"bron": "Rijksoverheid (Buitenlandse Zaken)", "url": "https://feeds.government.nl/ministries/ministry-of-foreign-affairs/news.rss"},
    {"bron": "Rijksoverheid (Defensie)", "url": "https://feeds.government.nl/ministries/ministry-of-defence/news.rss"},
]
# Trefwoorden per onderwerp (eenvoudige koppeling; wordt nagelopen door de maker)
TREFWOORDEN = {
    "wonen": ["woning", "huur", "wonen", "huizen", "hypotheek"],
    "zorg": ["zorg", "ziekenhuis", "huisarts", "ggz"],
    "migratie-integratie": ["asiel", "migrat", "vluchteling", "statushouder"],
    "klimaat": ["klimaat", "co2", "uitstoot"],
    "buitenland": ["buitenland", "ambassade", "sanctie", "navo", "oekra", "gaza", "israël", "europese top", "ministerie van buitenlandse zaken"],
    "defensie": ["defensie", "militair", "krijgsmacht", "navo", "marine", "leger"],
    "werk": ["werk", "banen", "werkloos", "loon"],
    "onderwijs": ["onderwijs", "school", "student"],
}

def onderwerpen_voor(tekst):
    t = tekst.lower()
    return [o for o, woorden in TREFWOORDEN.items() if any(w in t for w in woorden)]

def haal(url, pogingen=3):
    for i in range(pogingen):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "PocketPolitiek/0.1 (niet-commercieel)"})
            with urllib.request.urlopen(req, timeout=30) as r:
                return r.read()
        except Exception as e:
            if i == pogingen - 1:
                print(f"[waarschuwing] {url}: {e}", file=sys.stderr)
                return None
            time.sleep(5 * (i + 1))

def lees_feed(bron, data, maximaal=15):
    out = []
    root = ET.fromstring(data)
    for it in root.iter("item"):
        titel = (it.findtext("title") or "").strip()
        link = (it.findtext("link") or "").strip()
        datum = (it.findtext("pubDate") or "").strip()
        if not titel or not link:
            continue
        try:
            dt = datetime.strptime(datum, "%a, %d %b %Y %H:%M:%S %z").astimezone(timezone.utc)
            iso = dt.isoformat()
        except Exception:
            iso = None
        out.append({"bron": bron, "titel": titel, "link": link, "datum": iso, "onderwerpen": onderwerpen_voor(titel)})
    out.sort(key=lambda x: x["datum"] or "", reverse=True)
    return out[:maximaal]

def main():
    koppen = []
    for f in FEEDS:
        data = haal(f["url"])
        if data:
            koppen += lees_feed(f["bron"], data)
    koppen.sort(key=lambda x: x["datum"] or "", reverse=True)
    if not koppen:
        print("[waarschuwing] geen koppen opgehaald; bestaand bestand blijft staan", file=sys.stderr)
        return
    uit = {
        "bijgewerkt": datetime.now(timezone.utc).isoformat(),
        "toelichting": "Koppen uit gratis RSS-feeds van de genoemde bronnen. Klik op een kop om het artikel bij de bron te lezen.",
        "koppen": koppen[:40],
    }
    pad = Path(__file__).resolve().parent.parent / "data" / "nieuws.json"
    pad.write_text(json.dumps(uit, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{len(uit['koppen'])} koppen geschreven naar {pad}")

if __name__ == "__main__":
    main()
