"""Maakt voor elke wet een eigen pagina en een deelplaatje.

test/wet/<nummer>/index.html  een snelle pagina met de kern, de stemming, de bron en een knop naar de site
kaart/<nummer>.jpg            het plaatje dat X, LinkedIn, WhatsApp en nieuwssites tonen bij een link
test/embed/<nummer>/          een klein blok dat een nieuwssite in een artikel kan zetten

Zonder AI: alles komt uit data/. Alleen wat is veranderd, wordt opnieuw gemaakt.
Nodig: pillow, fonttools, brotli.
"""
import hashlib, html, io, json, math, re, sys
from pathlib import Path

BASIS = Path(__file__).resolve().parent.parent
DATA, KAART = BASIS / "data", BASIS / "kaart"
APP = BASIS / "test"           # bij de lancering: BASIS
PAD = "https://pocketpolitiek.nl/test/"
ROBOTS = '<meta name="robots" content="noindex, nofollow">\n'  # bij de lancering: leeg
MAAND = "januari februari maart april mei juni juli augustus september oktober november december".split()
VERSIE = "4"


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
        f = instantiateVariableFont(TTFont(BASIS / "fonts" / "hanken.woff2"), {"wght": dik})
        f.flavor = None
        b = io.BytesIO()
        f.save(b)
        _letter[dik] = b.getvalue()
    return ImageFont.truetype(io.BytesIO(_letter[dik]), maat)


def bol(kleur, r):
    """Een glazen knikker, eigen tekening."""
    from PIL import Image, ImageDraw, ImageFilter
    n = r * 8
    b = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    d = ImageDraw.Draw(b)
    donker, midden, licht = kleur
    d.ellipse((0, 0, n - 1, n - 1), fill=donker)
    g = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    e = ImageDraw.Draw(g)
    e.ellipse((n * .10, n * .12, n * .94, n * .97), fill=midden)
    e.ellipse((n * .38, n * .55, n * .88, n * .93), fill=licht)
    g = g.filter(ImageFilter.GaussianBlur(n * .09))
    b = Image.composite(Image.alpha_composite(b, g), Image.new("RGBA", (n, n), (0, 0, 0, 0)), b.getchannel("A"))
    d = ImageDraw.Draw(b)
    d.ellipse((n * .22, n * .16, n * .44, n * .31), fill=(255, 255, 255, 235))
    return b.resize((r * 2, r * 2), Image.LANCZOS)


def hoop(beeld, n, cx, cy, r, b):
    from PIL import Image, ImageDraw, ImageFilter
    p = sorted(((x, y) for y in range(-14, 15) for x in range(-14, 15)), key=lambda q: math.hypot(q[0] + (q[1] % 2) / 2, q[1] * .866))[:n]
    pos = [(cx + (x + (y % 2) / 2) * r * 2, cy + y * .866 * r * 2 * .72) for x, y in p]
    s = Image.new("RGBA", beeld.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(s)
    for x, y in pos:
        d.ellipse((x - r * .8, y + r * .2, x + r * 1.5, y + r * 1.5), fill=(4, 14, 24, 120))
    beeld.alpha_composite(s.filter(ImageFilter.GaussianBlur(r * .45)))
    for x, y in sorted(pos, key=lambda q: q[1]):
        beeld.alpha_composite(b, (round(x - r), round(y - r)))


BLAUW, ORANJE = ((12, 44, 168, 255), (38, 98, 250, 255), (122, 168, 255, 255)), ((176, 62, 4, 255), (250, 106, 30, 255), (255, 186, 132, 255))
_bol = {}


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
    im = Image.new("RGBA", (B, H), (10, 23, 34, 255))
    d = ImageDraw.Draw(im)
    for y in range(H):
        t = y / H
        d.line((0, y, B, y), fill=(round(8 + 14 * t), round(20 + 24 * t), round(33 + 32 * t), 255))
    d.text((64, 50), "Pocketpolitiek", font=letter(34, 600), fill=(247, 249, 251))
    d.text((B - 64, 54), w["stand"].split(",")[0], font=letter(26, 500), fill=(255, 201, 138), anchor="ra")
    stem = w["voor"] is not None
    for maat in (68, 62, 56, 50, 44):
        f = letter(maat, 600)
        r = breek(d, w["titel"], f, 1072)
        if len(r) <= (2 if stem else 4):
            break
    y = 126
    for x in r:
        d.text((62, y), x, font=f, fill=(247, 249, 251))
        y += round(maat * 1.1)
    if stem:
        R = 13
        for k, kl in (("b", BLAUW), ("o", ORANJE)):
            if k not in _bol:
                _bol[k] = bol(kl, R)
        d.text((62, 430), str(w["voor"]), font=letter(108, 500), fill=(247, 249, 251))
        d.text((66, 550), "voor", font=letter(28, 600), fill=(213, 224, 232))
        d.text((B - 64, 430), str(w["tegen"]), font=letter(108, 500), fill=(247, 249, 251), anchor="ra")
        d.text((B - 66, 550), "tegen", font=letter(28, 600), fill=(213, 224, 232), anchor="ra")
        hoop(im, w["voor"], 455 if w["tegen"] else 600, 448, R, _bol["b"])
        if w["tegen"]:
            hoop(im, w["tegen"], 790 if w["voor"] > 110 else 765, 448, R, _bol["o"])
    else:
        f2, y = letter(32, 450), max(y + 24, 330)
        for x in breek(d, w["v"], f2, 1050)[:5]:
            d.text((64, y), x, font=f2, fill=(213, 224, 232))
            y += 44
    KAART.mkdir(exist_ok=True)
    im.convert("RGB").save(KAART / f"{w['k']}.jpg", quality=84, optimize=True, progressive=True)


STIJL = """@font-face{font-family:Hanken;src:url(../../../fonts/hanken.woff2) format("woff2");font-weight:100 900;font-display:swap}
:root{color-scheme:light dark;--bg:#f3f7fa;--vak:#e3ecf2;--t:#0c2333;--m:#40576a;--l:#a13b00;--b:#1f5cf0;--o:#f2600f}@media (prefers-color-scheme:dark){:root{--bg:#0a1722;--vak:#142736;--t:#f7f9fb;--m:#a5b7c6;--l:#ffc98a;--b:#4a80ff;--o:#ff7426}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--t);font:17px/1.5 Hanken,system-ui,sans-serif}a{color:var(--l)}main{max-width:760px;margin:0 auto;padding:28px 20px 64px}
.merk{font-weight:600;font-size:20px;text-decoration:none;color:var(--t)}.stand{color:var(--l);font-weight:600;margin:36px 0 6px}h1{font-size:clamp(30px,6vw,50px);line-height:1.06;letter-spacing:-.04em;font-weight:600;margin:0 0 24px;text-wrap:balance}h2{font-size:20px;margin:0 0 4px}
.vak{background:var(--vak);border-radius:18px;padding:22px 24px;margin:0 0 24px}.vak p{margin:0 0 18px}.vak p:last-child{margin:0}.balk{display:flex;gap:3px;height:22px;border-radius:99px;overflow:hidden;margin:14px 0 10px}.balk i{background:var(--b)}.balk i+i{background:var(--o)}
.tel{display:flex;justify-content:space-between;font-weight:600}.tel b{font-size:40px;line-height:1;letter-spacing:-.05em}.p{color:var(--m);font-size:15px;margin:8px 0 0}.knop{display:inline-block;background:var(--t);color:var(--bg);text-decoration:none;font-weight:600;padding:14px 24px;border-radius:99px;margin:4px 0 24px}small{color:var(--m);display:block;font-size:14px}"""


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
<style>{STIJL}</style></head><body><main><a class="merk" href="../../">Pocketpolitiek</a>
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
body{{background:transparent}}main{{padding:0;max-width:none}}.vak{{margin:0;border-radius:16px}}.vak h1{{font-size:24px;letter-spacing:-.03em;margin:2px 0 10px}}.stand{{margin:0;font-size:14px}}.vak p.v{{margin:0 0 12px;font-size:16px}}.tel b{{font-size:28px}}.balk{{height:16px;margin:8px 0}}.voet{{display:flex;justify-content:space-between;gap:12px;margin-top:14px;font-size:14px}}@media (max-width:480px){{.vak{{padding:18px}}.vak h1{{font-size:20px}}.vak p.v{{font-size:15px;display:-webkit-box;-webkit-line-clamp:3;-webkit-box-orient:vertical;overflow:hidden}}}}</style></head>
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
                im = Image.new("RGBA", (1200, 630), (10, 23, 34, 255))
                d = ImageDraw.Draw(im)
                for y in range(630):
                    t = y / 630
                    d.line((0, y, 1200, y), fill=(round(8 + 14 * t), round(20 + 24 * t), round(33 + 32 * t), 255))
                for k, kl in (("b", BLAUW), ("o", ORANJE)):
                    if k not in _bol:
                        _bol[k] = bol(kl, 13)
                hoop(im, 91, 960, 300, 13, _bol["b"])
                hoop(im, 37, 1080, 480, 13, _bol["o"])
                d.text((64, 50), "Pocketpolitiek", font=letter(34, 600), fill=(247, 249, 251))
                y = 190
                for r in ("Dit deed", "Den Haag"):
                    d.text((60, y), r, font=letter(112, 600), fill=(247, 249, 251))
                    y += 112
                d.text((64, y + 34), per, font=letter(34, 500), fill=(255, 201, 138))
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
