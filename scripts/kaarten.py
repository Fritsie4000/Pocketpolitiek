"""Maakt voor elke wet een eigen pagina en een deelplaatje.

test/wet/<nummer>/index.html  een snelle pagina met de kern, de stemming, de bron en een knop naar de site
kaart/<nummer>.jpg            het plaatje dat X, LinkedIn, WhatsApp en nieuwssites tonen bij een link
test/embed/<nummer>/          een klein blok dat een nieuwssite in een artikel kan zetten

Zonder AI: alles komt uit data/. Alleen wat is veranderd, wordt opnieuw gemaakt.
Nodig: pillow, fonttools, brotli. Stijl: Blokken (groen, rood, geel, witte kaarten).
"""
import hashlib, html, io, json, math, re, sys
from pathlib import Path

BASIS = Path(__file__).resolve().parent.parent
DATA, KAART = BASIS / "data", BASIS / "kaart"
APP = BASIS / "test"           # bij de lancering: BASIS
PAD = "https://pocketpolitiek.nl/test/"
ROBOTS = '<meta name="robots" content="noindex, nofollow">\n'  # bij de lancering: leeg
MAAND = "januari februari maart april mei juni juli augustus september oktober november december".split()
VERSIE = "7"


def lees(naam):
    return json.loads((DATA / naam).read_text(encoding="utf-8"))


def datum(d):
    return f"{int(d[8:10])} {MAAND[int(d[5:7]) - 1]} {d[:4]}" if d else ""


def esc(t):
    return html.escape(t or "", quote=True)


def wetten():
    waarom, stemmen, ek, werk, archief = lees("waarom.json")["wetten"], lees("stemmen.json")["wetten"], lees("eerstekamer.json")["wetten"], lees("werk.json")["wetten"], lees("archief.json")["stukken"]
    plat = json.loads(re.search(r"const PLAT=(\{.*?\});?\n", (APP / "index.html").read_text(encoding="utf-8"))[1])
    klaar = {str(w["dossier"]): w for w in werk}
    rest = {(x.get("k") or "").split("-")[0]: x for x in archief if x["s"] == "wet"}
    for k in dict.fromkeys([*klaar, *rest]):
        w, a, r = waarom.get(k, {}), klaar.get(k), rest.get(k)
        titel = (plat.get(k) or w).get("t") or w.get("t")
        if not k or not titel or not w.get("v"):
            continue
        s = stemmen.get(k) or next((v for q, v in stemmen.items() if q.split("-")[0] == k), None)
        voor = tegen = None
        if a and s and not s.get("z"):
            voor, tegen = sum(s["voor"].values()), sum(s["tegen"].values())
        e = ek.get(k, {})
        stand = ("Goedgekeurd door beide Kamers" if e.get("status") == "aangenomen" else "Verworpen door de Eerste Kamer" if e.get("status") == "verworpen" else "Aangenomen door de Tweede Kamer, nu bij de Eerste Kamer" if e else "Aangenomen door de Tweede Kamer") if a else "Voorstel bij de Tweede Kamer"
        yield {"k": k, "titel": titel, "v": w["v"], "j": w["j"], "doc": w.get("doc"), "officieel": (a or {}).get("titel") or r["t"], "stand": stand, "dag": (a or {}).get("aangenomen") or r["d"], "a": bool(a),
               "voor": voor, "tegen": tegen, "s": s if voor is not None else None, "wijz": (a or {}).get("wijzigingen_aangenomen", 0)}


_letter = {}


def letter(maat, dik):
    from PIL import ImageFont
    from fontTools.ttLib import TTFont
    from fontTools.varLib.instancer import instantiateVariableFont
    if dik not in _letter:
        f = instantiateVariableFont(TTFont(BASIS / "fonts" / "schibsted.woff2"), {"wght": dik})
        f.flavor = None
        b = io.BytesIO()
        f.save(b)
        _letter[dik] = b.getvalue()
    return ImageFont.truetype(io.BytesIO(_letter[dik]), maat)


GEEL = (255, 203, 69)
GROND, WIT, INKT, GRIJS, GROEN, ROOD, DONKER = (243, 244, 246), (255, 255, 255), (21, 23, 30), (86, 91, 102), (13, 92, 70), (232, 69, 44), (201, 50, 24)


def zetels(n=150, rijen=7):
    """De plaatsen in de zaal, van links naar rechts. Zelfde vorm als in de app."""
    r = [84 + i * 18 for i in range(rijen)]
    aantal = [round(n * x / sum(r)) for x in r]
    aantal[-1] += n - sum(aantal)
    return sorted(((math.pi * (1 - i / (m - 1)), x) for x, m in zip(r, aantal) for i in range(m)), key=lambda p: (-p[0], p[1]))


def zaal(im, voor, tegen, cx, cy, schaal):
    """Tekent de stemming als de zaal: groen is voor, rood is tegen, open stemde niet mee."""
    from PIL import Image, ImageDraw
    q, B, H = 3, round(420 * schaal), round(215 * schaal)
    laag = Image.new("RGB", (B * q, H * q), WIT)
    d = ImageDraw.Draw(laag)
    n = max(150, voor + tegen)
    for i, (h, r) in enumerate(zetels(n)):
        x, y, s = (210 + r * math.cos(h)) * schaal * q, (205 - r * math.sin(h)) * schaal * q, 6.1 * schaal * q
        vak = (x - s, y - s, x + s, y + s)
        if i < voor:
            d.ellipse(vak, fill=GROEN)
        elif i >= n - tegen:
            d.ellipse(vak, fill=ROOD)
        else:
            d.ellipse(vak, outline=GRIJS, width=q)
    im.paste(laag.resize((B, H), Image.LANCZOS), (round(cx - B / 2), round(cy - 205 * schaal)))


def merk(im, d):
    """Het logo met de naam."""
    from PIL import Image, ImageDraw
    q = 4
    g = Image.new("RGB", (52 * q, 52 * q), GROND)
    e, k = ImageDraw.Draw(g), 52 * q / 40
    for i, (x, y) in enumerate([(4.8, 20), (6.8, 12.4), (12.4, 6.8), (20, 4.8), (12.4, 20), (16.2, 13.4), (27.6, 6.8), (33.2, 12.4), (35.2, 20), (23.8, 13.4), (27.6, 20)]):
        e.ellipse([(x - 2.7) * k, (y - 2.7) * k, (x + 2.7) * k, (y + 2.7) * k], fill=ROOD if i < 6 else GEEL)
    e.polygon([(p * k, r * k) for p, r in [(3.4, 24.6), (36.6, 24.6), (36.6, 34.6), (20, 39.4), (3.4, 34.6)]], fill=GROEN)
    im.paste(g.resize((52, 52), Image.LANCZOS), (56, 24))
    d.text((122, 50), "Pocketpolitiek", font=letter(32, 700), fill=INKT, anchor="lm")


def breek(d, tekst, f, breed):
    regels, r = [], ""
    for w in tekst.split():
        if d.textlength((r + " " + w).strip(), font=f) > breed and r:
            regels.append(r)
            r = w
        else:
            r = (r + " " + w).strip()
    return regels + [r]


def kaart(w):
    from PIL import Image, ImageDraw
    B, H = 1200, 630
    im = Image.new("RGB", (B, H), GROND)
    d = ImageDraw.Draw(im)
    merk(im, d)
    d.text((B - 56, 50), w["stand"].split(",")[0], font=letter(25, 600), fill=GROEN, anchor="rm")
    stem = w["voor"] is not None
    breed = 500 if stem else 1080
    for maat in (68, 62, 56, 50, 45, 40):
        f = letter(maat, 700)
        r = breek(d, w["titel"], f, breed)
        if len(r) <= (6 if stem else 3) and max(d.textlength(x, font=f) for x in r) <= breed:
            break
    y = 140
    for x in r:
        d.text((54, y), x, font=f, fill=INKT)
        y += round(maat * 1.08)
    if stem:
        d.rounded_rectangle((590, 104, 1176, 606), 34, fill=WIT)
        zaal(im, w["voor"], w["tegen"], 883, 440, 1.28)
        d.text((632, 545), f"{w['voor']} voor", font=letter(42, 700), fill=GROEN, anchor="lm")
        d.text((1134, 545), f"{w['tegen']} tegen", font=letter(42, 700), fill=DONKER, anchor="rm")
    else:
        f2, y = letter(32, 400), max(y + 24, 340)
        for x in breek(d, w["v"], f2, 1050)[:5]:
            d.text((56, y), x, font=f2, fill=GRIJS)
            y += 44
    KAART.mkdir(exist_ok=True)
    im.convert("RGB").save(KAART / f"{w['k']}.jpg", quality=84, optimize=True, progressive=True)


STIJL = """@font-face{font-family:Schibsted;src:url(../../../fonts/schibsted-400.woff2) format("woff2");font-weight:400;font-display:swap}@font-face{font-family:Schibsted;src:url(../../../fonts/schibsted-500.woff2) format("woff2");font-weight:500;font-display:swap}@font-face{font-family:Schibsted;src:url(../../../fonts/schibsted-600.woff2) format("woff2");font-weight:600;font-display:swap}@font-face{font-family:Schibsted;src:url(../../../fonts/schibsted-700.woff2) format("woff2");font-weight:700;font-display:swap}@font-face{font-family:Schibsted;src:url(../../../fonts/schibsted-800.woff2) format("woff2");font-weight:800;font-display:swap}
:root{color-scheme:light dark;--bg:#F3F4F6;--vak:#fff;--t:#15171E;--m:#565B66;--l:#0D5C46;--b:#0D5C46;--o:#E8452C;--r:#DADDE3}@media (prefers-color-scheme:dark){:root{--bg:#15171E;--vak:#23262F;--t:#F3F4F6;--m:#B4B8C2;--l:#7FD3AE;--b:#7FD3AE;--o:#FF7A5E;--r:#3A3E4A}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--t);font:17px/1.5 Schibsted,system-ui,sans-serif}a{color:var(--l)}main{max-width:760px;margin:0 auto;padding:24px 16px 64px}
.merk{font-weight:700;font-size:20px;letter-spacing:-.04em;text-decoration:none;color:var(--t);display:block}.stand{color:var(--l);font-weight:600;margin:30px 0 6px}h1{font-size:clamp(34px,6vw,54px);line-height:1.04;letter-spacing:-.055em;font-weight:700;margin:0 0 24px;text-wrap:balance}h2{font-size:19px;letter-spacing:-.03em;margin:0 0 4px}
.vak{background:var(--vak);border-radius:22px;padding:20px;margin:0 0 8px}.vak p{margin:0 0 18px}.vak p:last-child{margin:0}.balk{display:flex;gap:4px;height:12px;margin:14px 0 10px}.balk i{background:var(--b);border-radius:6px}.balk i+i{background:var(--o)}
.tel{display:flex;justify-content:space-between;font-weight:600}.tel b{font-size:40px;line-height:1;letter-spacing:-.05em}.p{color:var(--m);font-size:15px;margin:8px 0 0}.knop{display:inline-block;background:#0D5C46;color:#fff;text-decoration:none;font-weight:600;padding:14px 24px;border-radius:99px;margin:12px 0 24px}small{color:var(--m);display:block;font-size:14px}"""


def heel(t):
    return re.sub(r"[^\s-]+(?:-[^\s-]+)+", lambda m: f'<span style="white-space:nowrap">{m[0]}</span>', esc(t))


def rij(o):
    return ", ".join(f"{esc(f)} {n}" for f, n in sorted(o.items(), key=lambda x: -x[1]))


def stemblok(w):
    if w["voor"] is None:
        return ""
    return (f'<div class="vak"><h2>Zo stemde de Tweede Kamer</h2><div class="balk"><i style="flex:{w["voor"]}"></i>' + (f'<i style="flex:{w["tegen"]}"></i>' if w["tegen"] else "") + f'</div><div class="tel"><span><b>{w["voor"]}</b> voor</span><span><b>{w["tegen"]}</b> tegen</span></div>'
            f'<p class="p">Voor: {rij(w["s"]["voor"])}.</p>' + (f'<p class="p">Tegen: {rij(w["s"]["tegen"])}.</p>' if w["tegen"] else "") + "</div>")


def pagina(w):
    u, kern = f"{PAD}wet/{w['k']}/", re.sub(r"\s+", " ", w["v"])
    ld = {"@context": "https://schema.org", "@type": "Legislation", "name": w["titel"], "alternateName": w["officieel"], "legislationIdentifier": w["k"], "description": kern, "url": u, "inLanguage": "nl", "jurisdiction": "NL"}
    vraag = ("Wat verandert er?", "Wat merk jij ervan?") if w["a"] else ("Wat verandert er als dit doorgaat?", "Wat zou jij ervan merken?")
    return f"""<!DOCTYPE html>
<html lang="nl"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
{ROBOTS}<title>{esc(w['titel'])} | Pocketpolitiek</title>
<meta name="description" content="{esc(kern[:155])}"><link rel="canonical" href="{u}">
<meta property="og:type" content="article"><meta property="og:locale" content="nl_NL"><meta property="og:site_name" content="Pocketpolitiek"><meta property="og:url" content="{u}">
<meta property="og:title" content="{esc(w['titel'])}"><meta property="og:description" content="{esc(kern[:190])}">
<meta property="og:image" content="https://pocketpolitiek.nl/kaart/{w['k']}.jpg"><meta property="og:image:width" content="1200"><meta property="og:image:height" content="630"><meta property="og:image:alt" content="{esc(w['titel'])}. {esc(w['stand'])}{'' if w['voor'] is None else f". {w['voor']} voor, {w['tegen']} tegen"}.">
<meta name="twitter:card" content="summary_large_image">
<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False).replace('<', chr(92) + 'u003c')}</script>
<style>{STIJL}</style><script src="../../../meting.js" defer></script></head><body><main><a class="merk" href="../../">Pocketpolitiek</a>
<p class="stand">{esc(w['stand'])}</p><h1>{heel(w['titel'])}</h1>
<div class="vak"><h2>{vraag[0]}</h2><p>{esc(w['v'])}</p><h2>{vraag[1]}</h2><p>{esc(w['j'])}</p>{'<small>De Tweede Kamer heeft dit voorstel nog aangepast. Deze uitleg gaat over de hoofdlijn.</small>' if w['wijz'] else ''}</div>
{stemblok(w)}<a class="knop" href="../../#wet/{w['k']}">Bekijk alles over deze wet</a>
<small>{'Aangenomen door de Tweede Kamer op' if w['a'] else 'Ingediend op'} {datum(w['dag'])}. Officiële titel: {esc(w['officieel'])}. Kamerstuk {w['k']}.</small>
<small>Bron: open data van de Tweede Kamer. Uitleg geschreven met AI op basis van de <a href="https://www.tweedekamer.nl/kamerstukken/detail?id={w['doc']}&amp;did={w['doc']}">officiële toelichting</a>.</small></main></body></html>
"""


def embed(w):
    return f"""<!DOCTYPE html>
<html lang="nl"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta name="robots" content="noindex">
<title>{esc(w['titel'])}</title><style>{STIJL}
body{{background:transparent}}main{{padding:0;max-width:none}}.vak{{margin:0;border:1px solid var(--r)}}.vak h1{{font-size:24px;letter-spacing:-.03em;margin:2px 0 10px}}.stand{{margin:0;font-size:14px}}.vak p.v{{margin:0 0 12px;font-size:16px}}.tel b{{font-size:28px}}.balk{{height:12px;margin:8px 0}}.voet{{display:flex;justify-content:space-between;gap:12px;margin-top:14px;font-size:14px}}@media (max-width:480px){{.vak{{padding:18px}}.vak h1{{font-size:20px}}.vak p.v{{font-size:15px;display:-webkit-box;-webkit-line-clamp:3;-webkit-box-orient:vertical;overflow:hidden}}}}</style></head>
<body><main><div class="vak"><p class="stand">{esc(w['stand'])}</p><h1>{esc(w['titel'])}</h1><p class="v">{esc(w['v'])}</p>
{'' if w['voor'] is None else f'<div class="balk"><i style="flex:{w["voor"]}"></i>' + (f'<i style="flex:{w["tegen"]}"></i>' if w['tegen'] else '') + f'</div><div class="tel"><span><b>{w["voor"]}</b> voor</span><span><b>{w["tegen"]}</b> tegen</span></div>'}
<div class="voet"><a href="{PAD}wet/{w['k']}/" target="_blank" rel="noopener">Lees verder op Pocketpolitiek</a><span class="p" style="margin:0">Bron: Tweede Kamer</span></div></div></main></body></html>
"""


def edities():
    """Elke week een vast adres met een eigen deelbeeld. De app beslist zelf of er die week is vergaderd."""
    import datetime
    from PIL import Image, ImageDraw
    dag_, nu = datetime.date(2026, 2, 23), datetime.date.today()
    druk = {}
    for x in lees("archief.json")["stukken"]:
        if x["s"] == "debat":
            d = datetime.date.fromisoformat(x["d"])
            if d <= nu:
                m = d - datetime.timedelta(days=d.weekday())
                druk[m] = druk.get(m, 0) + 1
    while dag_ <= nu:
        if druk.get(dag_, 0) >= 3:
            e = dag_ + datetime.timedelta(days=4)
            per = f"{dag_.day}{'' if dag_.month == e.month else ' ' + MAAND[dag_.month - 1]} tot en met {e.day} {MAAND[e.month - 1]} {e.year}"
            u, naam = f"{PAD}editie/{dag_}/", f"editie-{dag_}.jpg"
            if not (KAART / naam).exists():
                im = Image.new("RGB", (1200, 630), GROND)
                d = ImageDraw.Draw(im)
                merk(im, d)
                y = 170
                for r in ("Dit deed", "Den Haag"):
                    d.text((52, y), r, font=letter(108, 700), fill=INKT)
                    y += 112
                d.rounded_rectangle((664, 104, 1176, 606), 34, fill=WIT)
                d.text((56, 480), per, font=letter(31, 600), fill=GROEN, anchor="lm")
                zaal(im, 150, 0, 920, 455, 1.12)
                im.convert("RGB").save(KAART / naam, quality=84, optimize=True, progressive=True)
            p = APP / "editie" / str(dag_) / "index.html"
            p.parent.mkdir(parents=True, exist_ok=True)
            tekst = f"""<!DOCTYPE html>
<html lang="nl"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
{ROBOTS}<title>Dit deed Den Haag, {per} | Pocketpolitiek</title><meta name="description" content="Wat de Tweede en Eerste Kamer besloten, in een paar minuten lezen."><link rel="canonical" href="{u}">
<meta property="og:type" content="article"><meta property="og:locale" content="nl_NL"><meta property="og:site_name" content="Pocketpolitiek"><meta property="og:url" content="{u}"><meta property="og:title" content="Dit deed Den Haag, {per}"><meta property="og:description" content="Wat de Tweede en Eerste Kamer besloten, in een paar minuten lezen.">
<meta property="og:image" content="https://pocketpolitiek.nl/kaart/{naam}"><meta property="og:image:width" content="1200"><meta property="og:image:height" content="630"><meta name="twitter:card" content="summary_large_image">
<script>location.replace("../../#editie/{dag_}")</script></head><body><p><a href="../../#editie/{dag_}">Lees de editie van {per}</a></p></body></html>
"""
            if not p.exists() or p.read_text(encoding="utf-8") != tekst:
                p.write_text(tekst, encoding="utf-8")
        dag_ += datetime.timedelta(days=7)


def main():
    edities()
    boek = BASIS / "kaart" / "stand.json"
    oud = json.loads(boek.read_text()) if boek.exists() else {}
    nieuw, n = {}, 0
    for w in wetten():
        h = hashlib.md5(json.dumps([VERSIE, w["titel"], w["stand"].split(",")[0], w["voor"], w["tegen"], None if w["voor"] is not None else w["v"]]).encode()).hexdigest()[:10]
        nieuw[w["k"]] = h
        if oud.get(w["k"]) != h or not (KAART / f"{w['k']}.jpg").exists():
            kaart(w)
            n += 1
        for map_, tekst in (("wet", pagina(w)), ("embed", embed(w))):
            p = APP / map_ / w["k"] / "index.html"
            p.parent.mkdir(parents=True, exist_ok=True)
            if not p.exists() or p.read_text(encoding="utf-8") != tekst:
                p.write_text(tekst, encoding="utf-8")
    boek.parent.mkdir(exist_ok=True)
    boek.write_text(json.dumps(nieuw, separators=(",", ":")))
    print(len(nieuw), "wetpagina's,", n, "nieuwe plaatjes")


if __name__ == "__main__":
    main()
