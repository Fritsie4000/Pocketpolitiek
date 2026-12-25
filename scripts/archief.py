"""Maakt het volledige archief sinds 23 februari 2026 uit de open data van de Tweede Kamer (CC0).

data/archief.json  wetsvoorstellen, begrotingen, verdragen, nota's en debatten
data/moties.json   alle moties met uitslag
data/brieven.json  alle Kamerbrieven
data/stemmen.json  per wet welke fracties voor en tegen stemden

Elk stuk krijgt een ministerie en een of meer onderwerpen. Dat gebeurt met vaste regels, zonder AI.
Aan het eind volgt een controle: het aantal stukken moet kloppen met wat de Tweede Kamer zelf telt.
"""
import collections, datetime, difflib, json, re, sys, time, unicodedata, urllib.parse, urllib.request
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "data"
API = "https://gegevensmagazijn.tweedekamer.nl/OData/v4/2.0/"
# De start van het kabinet-Jetten: 23 februari 2026, Nederlandse tijd.
SINDS = "2026-02-22T23:00:00Z"
BEGIN = "2026-02-23"
GEEN = "Geen ministerie gekoppeld"
RAAD = [(r"energieraad", "Klimaat en Groene Groei"), (r"telecomraad", "Economische Zaken en Klimaat"), (r"landbouw- en visserijraad", "Landbouw, Visserij, Voedselzekerheid en Natuur"),
        (r"ecofin|eurogroep", "Financiën"), (r"jbz-raad", "Justitie en Veiligheid"), (r"transportraad", "Infrastructuur en Waterstaat"), (r"raad voor concurrentievermogen", "Economische Zaken en Klimaat")]

# Begrotingshoofdstuk -> ministerie
HOOFDSTUK = {"III": "Algemene Zaken", "I": "Algemene Zaken", "IV": "Binnenlandse Zaken en Koninkrijksrelaties", "H": "Binnenlandse Zaken en Koninkrijksrelaties",
    "V": "Buitenlandse Zaken", "VI": "Justitie en Veiligheid", "VII": "Binnenlandse Zaken en Koninkrijksrelaties", "IIA": "Binnenlandse Zaken en Koninkrijksrelaties", "IIB": "Binnenlandse Zaken en Koninkrijksrelaties",
    "VIII": "Onderwijs, Cultuur en Wetenschap", "IX": "Financiën", "IXA": "Financiën", "IXB": "Financiën", "X": "Defensie", "K": "Defensie", "XII": "Infrastructuur en Waterstaat", "A": "Infrastructuur en Waterstaat", "J": "Infrastructuur en Waterstaat",
    "XIII": "Economische Zaken en Klimaat", "XIV": "Landbouw, Visserij, Voedselzekerheid en Natuur", "F": "Landbouw, Visserij, Voedselzekerheid en Natuur", "XV": "Sociale Zaken en Werkgelegenheid", "XVI": "Volksgezondheid, Welzijn en Sport",
    "XVII": "Buitenlandse Handel en Ontwikkelingssamenwerking", "XX": "Asiel en Migratie", "XXII": "Volkshuisvesting en Ruimtelijke Ordening", "XXIII": "Klimaat en Groene Groei", "M": "Klimaat en Groene Groei", "B": "Binnenlandse Zaken en Koninkrijksrelaties", "C": "Binnenlandse Zaken en Koninkrijksrelaties"}
COMMISSIE = {"Binnenlandse Zaken": "Binnenlandse Zaken en Koninkrijksrelaties", "Koninkrijksrelaties": "Binnenlandse Zaken en Koninkrijksrelaties", "Economische Zaken": "Economische Zaken en Klimaat",
    "Europese Zaken": "Buitenlandse Zaken", "Digitale Zaken": "Economische Zaken en Klimaat"}

CATEGORIE = [("financien", "Financiën"), ("landbouw", "Landbouw, Visserij, Voedselzekerheid en Natuur"), ("klimaat", "Klimaat en Groene Groei"), ("natuur-en-milieu", "Infrastructuur en Waterstaat"), ("infrastructuur", "Infrastructuur en Waterstaat"),
    ("onderwijs", "Onderwijs, Cultuur en Wetenschap"), ("zorg", "Volksgezondheid, Welzijn en Sport"), ("migratie", "Asiel en Migratie"), ("economie", "Economische Zaken en Klimaat"), ("internationaal", "Buitenlandse Zaken"), ("huisvesting", "Volkshuisvesting en Ruimtelijke Ordening"),
    ("sociale-zaken", "Sociale Zaken en Werkgelegenheid"), ("justitie", "Justitie en Veiligheid"), ("binnenlandse", "Binnenlandse Zaken en Koninkrijksrelaties"), ("koninkrijk", "Binnenlandse Zaken en Koninkrijksrelaties")]

# Ministerie -> onderwerp dat er altijd bij hoort
BASIS = {"Asiel en Migratie": "migratie-integratie", "Binnenlandse Zaken en Koninkrijksrelaties": "politiek-bestuur", "Buitenlandse Handel en Ontwikkelingssamenwerking": "buitenland", "Buitenlandse Zaken": "buitenland",
    "Defensie": "defensie", "Economische Zaken en Klimaat": "economie-inkomen", "Financiën": "economie-inkomen", "Infrastructuur en Waterstaat": "verkeer", "Justitie en Veiligheid": "veiligheid", "Klimaat en Groene Groei": "klimaat",
    "Landbouw, Visserij, Voedselzekerheid en Natuur": "landbouw", "Langdurige Zorg, Jeugd en Sport": "zorg", "Onderwijs, Cultuur en Wetenschap": "onderwijs", "Sociale Zaken en Werkgelegenheid": "werk",
    "Volksgezondheid, Welzijn en Sport": "zorg", "Volkshuisvesting en Ruimtelijke Ordening": "wonen", "Werk en Participatie": "werk", "Algemene Zaken": "politiek-bestuur"}

# Woorden -> onderwerp. De eerste treffer is het hoofdonderwerp, een tweede mag erbij.
WOORDEN = [(o, re.compile(r, re.I)) for o, r in [
    ("digitalisering-ai", r"(?-i:\bAI\b)|kunstmatige intelligentie|algoritm|digitale (zaken|overheid|infrastructuur|autonomie|weerbaarheid|geletterdheid|euro|dienst|identiteit)|digitalisering|cyber|desinformatie|deepfake|sociale media|social media|telecom|big tech|\bcloud|persoonsgegevens|\bprivacy|internetplatform|online platform|\bchips|halfgeleider|quantum|datacent"),
    ("migratie-integratie", r"asiel|vreemdeling|migrant|migratie|vluchteling|statushouder|inburger|(?-i:\bCOA\b)|(?-i:\bIND\b)|spreidingswet|ongedocumenteerd|uitgeprocedeerd|terugkeerbeleid|nederlanderschap|\bintegratie(beleid)?\b|oekra[iï]ense ontheemden|ontheemden|gezinshereniging|Dublin(claim|verordening)"),
    ("wonen", r"woning|woningbouw|huurders|huurverhog|huurprij|huurtoeslag|huisvesting|volkshuisvest|hypothe|ruimtelijke ordening|bouwregel|bouwgrond|leegstand|woonco|woonwagen|wooncrisis|nieuwbouw|verhuurder|corporatie|hospita|dakloos|dakloz|maatschappelijke opvang|servicekosten|splitsing van"),
    ("onderwijs", r"onderwijs|leerling|student|\bschool|scholen|scholier|studie(financ|schuld|toelage|beurs)|\bmbo\b|\bhbo\b|universiteit|leraar|leraren|docent|wetenschap|basisvaardigheden|leerplicht|basisbeurs|(?-i:\bDUO\b)|laaggeletterd"),
    ("zorg", r"\bzorg\b(?! (te )?(dragen|voor dragen|draagt))|zorg(verlener|aanbieder|verzeker|personeel|kosten|toeslag|instelling|fraude|akkoord|plicht)|jeugdzorg|jeugdhulp|jeugdbescherm|ziekenhui|huisarts|pati[eë]nt|geneesmiddel|medicijn|medicatie|vaccin|\bggz\b|verpleeg|wijkverple|mantelzorg|abortus|tabak|vape|\broken\b|rookverbod|verslav|alcohol|obesitas|dementie|gehandicapt|\bWmo\b|\bWlz\b|persoonsgebonden budget|eigen risico|pandemi|infectieziekte|orgaandona|lichaamsmateriaal|embryo|ambulance|spoedeisende|gezondheid|kanker|Q-koorts|\bME/CVS|long covid|euthanas|vrouwengezondheid|geboortezorg|apothe"),
    ("defensie", r"defensie|krijgsmacht|\bNAVO|militair|\bmarine\b|landmacht|luchtmacht|veteran|munitie|kazerne|reservist|dienstplicht|vredesmissie|wapensyste|\bF-35|\bdrone|marechaussee|\bMIVD|ASPIDES|artikel[ -]100|onderzee|fregat|laagvlieg"),
    ("landbouw", r"landbouw|\bboer(en)?\b|agrari|veehouder|visser|\bmest|stikstof|dierenwelzijn|dierproef|\bdieren\b|voedselzeker|gewasbescherm|bestrijdingsmiddel|pesticide|glyfosaat|glastuinbouw|tuinbouw|pluimvee|varken|melkvee|jacht\b|\bNVWA|vogelgriep|pachters|pachtst|(?-i:\bGLB\b)|platteland"),
    ("natuur", r"(?<!Voedselzekerheid en )(?<!Voedselkwaliteit en )\bnatuur(?!lijk|kund|geweld|gas)|stikstof|biodivers|(?-i:\bbos\b)|\bbos(sen|bouw|beheer)\b|Natura 2000|(?-i:\bwolf)|\bwolven|\bgans|\bganzen|faunabeheer|weidevogel|bijenst|insecten|klimaatadaptat|klimaatbestendig|weerextrem|wateroverlast|hoogwater|overstroming|\bdroogte|waterveilig|(?-i:\b[dD]ijken\b|\bdijk\b)|dijkversterking|deltafonds|deltaprogramma|zoetwater|grondwater|oppervlaktewater|drinkwater|zwemwater|waterkwaliteit|waterbeleid|waterbeheer|waterschap(?!sbestuurder|swet)|Kaderrichtlijn Water|(?-i:\bKRW\b)|waterrobuust|water en bodem|bodemkwaliteit|bodemdaling|\brivier|\bWadden|Waddenzee|IJsselmeer|Noordzeenatuur|\bPFAS|bestrijdingsmiddelen in (het )?water|microplastic|\briool|afvalwater"),
    ("klimaat", r"klimaat(?!adaptat|bestendig)|energie|broeikas|\bCO2|kernenergie|kerncentrale|windpark|windmolen|wind op zee|zonnepan|warmtenet|warmtepomp|netcongestie|stroomnet|gaswinning|gasopslag|gasvoorraad|groen gas|\bwaterstof|mijnbouw|afval(?!water)|circulair|milieu|luchtkwaliteit|schone lucht|asbest|plastic|\bstatiegeld|verduurzam|duurzaamheid|geothermie|elektriciteit|fossiel|aardbevingen|Groningen"),
    ("verkeer", r"\bverkeer|wegverkeer|\bspoor|(?-i:\bNS\b)|ProRail|\btrein|\bbus(sen|vervoer|lijn)|openbaar vervoer|\bov\b|snelweg|rijkswegen|\bwegen\b|(?-i:\bA\d{1,2}\b|\bN\d{2,3}\b)|rijbewijs|(?-i:\bCBR\b)|\bfiets|verkeersveilig|automobilist|vrachtwagen|vrachtverkeer|luchtvaart|schiphol|vliegveld|vliegtuig|vliegtarie|lelystad airport|luchthaven|\bhaven|scheepvaart|binnenvaart|zeevaart|\bbrug(gen)?\b|\btunnel|mobiliteit|\bMIRT|vervoer|taxi|verzorgingsplaats|laadpa|scheepsbouw|maritiem"),
    ("veiligheid", r"politie\b|politieagent|criminalit|misda|strafrecht|strafvorder|gevangenis|\bDJI\b|gedetineerd|\btbs|terroris|terreur|extremis|radicalis|openbare orde|\bdemonstra|rechtspraak|\brechters?\b|rechterlijk|rechtsbijstand|advocat|openbaar ministerie|(?-i:\bOM\b)|officier van justitie|ondermijn|\bdrugs|mensenhandel|femicide|huiselijk geweld|seksueel (geweld|misbruik|grensover)|zeden|slachtoffer|brandweer|rampen|crisisbeheers|nationale veiligheid|(?-i:NCTV|AIVD)|antisemit|witwas|vuurwerk|kansspel|gokken|wapenbezit|jeugdcrimin|\bcoffeeshop|zelfverdedig|(?-i:\bJBZ)|prostitu|sekswerk|affectieschade|kroongetuig|rechtsstaat en rechtsorde"),
    ("werk", r"arbeidsmarkt|arbeidsomstand|arbeidsongeschikt|arbeidsvoorwaard|arbeidsrecht|arbeidsinspectie|werknemer|werkgever|werkgelegen|werkloos|werkzoekend|(?-i:\bWW\b)|(?-i:\bWIA\b)|(?-i:\bWAO\b)|(?-i:\bUWV\b)|\bzzp|zelfstandigen|uitzend|minimumloon|\bcao|bijstand(sgerecht|suitker|sgezin|sniveau)?\b|participatiewet|sociale werkpla|loondoorbetaling|ontslag|\bSUWI|re-integratie|zwangerschapsverlof|\bverlof|banenafspraak|beroepsziekte|kinderopvang|pensioen|\bAOW\b"),
    ("economie-inkomen", r"belasting|\bbtw\b|accijns|toeslagen|koopkracht|armoede|schuld(en|hulp|enaanpak)|bestaanszekerheid|begrotingstekort|staatsschuld|\bbank(en|ier)?\b|inflatie|bedrijfsleven|\bmkb\b|ondernemer|industrie|innovati|midden- en kleinbedrijf|consument|mededinging|box 3|verzekeraar|financi[eë]le (markten|sector)|brede welvaart|vestigingsklimaat|winkel|horeca|toerisme|staatsdeelneming|deelnemingenbeleid|kinderbijslag|kindgebonden|\beuro(groep|zone)|sparen|contant geld|regeldruk|postmarkt|\bPostNL|Rijks Financi|postwet|Ecofin|Najaarsnota|Voorjaarsnota"),
    ("samenleven", r"\bcultuur|museum|musea|bibliothe|publieke omroep|\bomroep|media(wet|beleid|begroting|bestel)|journalist|\bpers(vrijheid|veiligheid)|erfgoed|slavernij|\bsport|topsport|emancip|lhbt|discrimin|racis|moslim|islam|religi|\bkerk|moskee|gelijke behandeling|vrijwilliger|eenzaam|jongeren(beleid|werk)|koningsdag|sinterklaas|zwarte piet|holocaust|tweede wereldoorlog|herdenk|canon|auteursrecht|kunst(enaar|en)?\b|muziek|\bfilm|boeken|maatschappelijke diensttijd|grensoverschrijdend gedrag"),
    ("buitenland", r"oekra[iï]n|rusland|russisch|isra[eë]l|gaza|palestij|westelijke jordaan|libanon|\biran|syri[eë]|turkije|\bchina|chinees|taiwan|verenigde staten|amerika|\btrump|afrika|soedan|congo|marokko|venezuela|internationaal strafhof|(?-i:\bVN\b)|verenigde naties|mensenrechten in|ontwikkelingssamenwerking|ontwikkelingshulp|humanitair|ambassade|diploma(tie|tiek)|sancties tegen|europese (raad|unie|commissie|top)|\bEU-(uitbreiding|top|begroting|lidstaten)|(?-i:\bMFK\b)|handelsverdrag|mercosur|raad buitenlandse|associatieverdrag|consulair|wapenexport|investeringsbescherm|raad van europa"),
    ("politiek-bestuur", r"gemeentefonds|gemeenteraad|gemeentewet|herindeling|samenvoeging van de gemeenten|provinciefonds|provinciale staten|politieke reclame|burgemeester|verkiezing|kiesraad|kieswet|referend|grondwet|ambtena|rijksdienst|wet open overheid|\bWoo\b|archiefwet|lobby|integriteit|parlement|formatie|koninklijk huis|\bkoning\b|bonaire|sint eustatius|\bsaba\b|aruba|cura[cç]ao|sint maarten|caribisch|koninkrijksrelaties|topinkomens|(?-i:\bWNT\b)|decentrale overhed|omgevingswet|burgerberaad|toeslagenaffaire|hersteloperatie toeslagen|uitvoeringsorganisatie|raad van state|algemene rekenkamer|discriminatietoezicht|politieke partij|comptabiliteit"),
]]
# Vaste Europese vergaderdossiers en verzameldossiers zeggen weinig; daar telt alleen het onderwerp zelf.
VAAG = re.compile(r"^(Vaststelling van de begroting|Wijziging van de begroting|Raad voor|Europese Raad|Nieuwe Commissievoorstellen|Brede Welvaart|Regeling van werk|Najaarsnota|Voorjaarsnota|Miljoenennota)", re.I)


def haal(entiteit, filter_, rest, orde="Id"):
    rijen = []
    while True:
        q = f"$filter={filter_}&$orderby={orde}&$top=250&$skip={len(rijen)}&{rest}"
        url = API + entiteit + "?" + urllib.parse.quote(q, safe="/?&=$(),':;+-")
        for poging in range(10):
            try:
                with urllib.request.urlopen(url, timeout=120) as r:
                    blok = json.load(r)["value"]
                break
            except Exception as fout:
                if poging == 9:
                    raise
                print("opnieuw:", fout)
                time.sleep(min(45, 6 * (poging + 1)))
        rijen += blok
        print(entiteit, len(rijen), flush=True)
        if len(blok) < 250:
            return rijen


def tel(entiteit, filter_):
    with urllib.request.urlopen(API + entiteit + "?" + urllib.parse.quote(f"$filter={filter_}&$count=true&$top=0", safe="/?&=$(),':;+-"), timeout=90) as r:
        return json.load(r)["@odata.count"]


def van_functie(functie):
    functie = (functie or "").strip()
    if functie == "minister-president":
        return "Algemene Zaken"
    m = re.match(r"^(?:minister|staatssecretaris)(?: van| voor)? (.+)$", functie)
    return m.group(1) if m and m.group(1) in BASIS else None


def van_commissie(naam):
    naam = re.sub(r"^vaste commissie voor ", "", (naam or "").strip())
    naam = COMMISSIE.get(naam, naam)
    return naam if naam in BASIS else None


def schoon(s):
    return re.sub(r"\s+", " ", s or "").strip()


def onderwerpen(tekst, dossier, ministerie):
    """Hooguit drie: eerst wat het stuk zelf zegt, dan het dossier, dan het ministerie."""
    uit = []
    for o, r in WOORDEN:
        m = r.search(tekst)
        if m:
            uit.append((m.start(), o))
    uit = [o for _, o in sorted(uit)][:2]
    if dossier and not VAAG.match(dossier) and len(uit) < 2:
        uit += [o for o, r in WOORDEN if r.search(dossier)][:1]
    basis = BASIS.get(ministerie)
    if basis:
        uit.append(basis)
    uit = list(dict.fromkeys(uit))[:3]
    return uit or ["overig"]


def uitslag(besluiten):
    s = [b["BesluitSoort"] or "" for b in besluiten]
    if any(x == "Stemmen - aangenomen" or x == "Overgenomen" or x == "Stemmen - zonder stemming aannemen" for x in s):
        return "aangenomen"
    if "Stemmen - verworpen" in s:
        return "verworpen"
    if any("ingetrokken" in x or "vervallen" in x for x in s):
        return "ingetrokken"
    if any("aangehouden" in x for x in s):
        return "aangehouden"
    return ""


def kernwoorden(s):
    s = unicodedata.normalize("NFD", re.sub(r"\([^)]*\d+/\d+[^)]*\)", "", s or "")).encode("ascii", "ignore").decode().lower()
    return set(re.findall(r"[a-z0-9]+", s)) - {"tweeminutendebat", "minutendebat", "commissiedebat", "debat", "de", "het", "een", "en", "van", "in", "voor", "over", "d", "raad", "inclusief"}


def koppel_tweeminuten(acts, cds):
    """Een tweeminutendebat rondt een commissiedebat af. De Tweede Kamer zet de datum daarvan in de titel, zoals (CD 24/9).
    We zoeken op die dag het commissiedebat met dezelfde naam. Is dat niet duidelijk, dan koppelen we niet."""
    uit, over = {}, []
    for a in acts:
        t = schoon(a["Onderwerp"])
        m = re.search(r"\bC(?:D|ommissiedebat)\.?\s*(?:d\.d\.\s*)?(\d{1,2})[/-](\d{1,2})", t)
        if "tweeminutendebat" not in a["Soort"].lower() or not m:
            continue
        dag, maand, eigen = int(m[1]), int(m[2]), (a["Datum"] or "")[:10]
        jaar = int(eigen[:4]) - (f"{maand:02}-{dag:02}" > eigen[5:])
        w, l = kernwoorden(t), []
        for c in cds:
            if (c["Datum"] or "")[:10] == f"{jaar}-{maand:02}-{dag:02}" and c["Status"] not in ("Geannuleerd", "Verplaatst"):
                v = kernwoorden(c["Onderwerp"])
                l.append((len(w & v) / max(1, min(len(w), len(v))), c["Nummer"], c))
        l.sort(key=lambda x: x[:2], reverse=True)
        if l and l[0][0] >= .5 and (len(l) == 1 or l[0][0] - l[1][0] >= .19):
            uit[a["Nummer"]] = l[0][2]
        else:
            over.append(t)
    return uit, over


def dossier_van(z):
    d = (z["Kamerstukdossier"] or [None])[0]
    return d or {}


def main():
    zaakf = "Verwijderd eq false and Soort eq '{}' and GestartOp ge " + SINDS
    rest = ("$select=Id,Nummer,Soort,Titel,Citeertitel,Onderwerp,GestartOp,Kabinetsappreciatie,Volgnummer&$expand=ZaakActor($select=ActorNaam,ActorFractie,Functie,Relatie),"
            "Kamerstukdossier($select=Nummer,Toevoeging,Titel),Besluit($select=BesluitSoort),Agendapunt($select=Id,Onderwerp;$expand=Activiteit($select=Nummer,Soort,Datum,Voortouwnaam))")
    zaken, controle = {}, {}
    for soort in ("Wetgeving", "Initiatiefwetgeving", "Begroting", "Verdrag", "Initiatiefnota", "Brief regering", "Motie"):
        zaken[soort] = haal("Zaak", zaakf.format(soort), rest)
        controle[soort] = [len({z["Nummer"] for z in zaken[soort]}), tel("Zaak", zaakf.format(soort))]
    debatf = f"Verwijderd eq false and Datum ge {SINDS} and (startswith(Soort,'Plenair debat') or Soort eq 'Commissiedebat' or Soort eq 'Wetgevingsoverleg' or Soort eq 'Notaoverleg')"
    acts = haal("Activiteit", debatf, "$select=Nummer,Soort,Onderwerp,Datum,Status,Besloten,Voortouwnaam&$expand=ActiviteitActor($select=Functie,Relatie)")
    controle["Debatten"] = [len({a["Nummer"] for a in acts}), tel("Activiteit", debatf)]

    vroeger = haal("Activiteit", f"Verwijderd eq false and Datum ge 2025-07-01T00:00:00Z and Datum lt {SINDS} and (Soort eq 'Commissiedebat' or Soort eq 'Wetgevingsoverleg' or Soort eq 'Notaoverleg')", "$select=Nummer,Soort,Onderwerp,Datum,Status")
    voorganger, los = koppel_tweeminuten(acts, [a for a in acts if not a["Soort"].startswith("Plenair")] + vroeger)
    vervolg = {c["Nummer"]: n for n, c in voorganger.items()}
    print("Tweeminutendebatten gekoppeld:", len(voorganger), "| niet gevonden:", los)

    # 1. Ministerie per brief en wet staat vast; per dossier onthouden we welk ministerie erover schrijft.
    per_dossier = collections.defaultdict(collections.Counter)

    def indiener_min(z):
        for a in z["ZaakActor"]:
            if a["Relatie"] in ("Indiener", "Medeindiener"):
                m = van_functie(a["Functie"])
                if m:
                    return m
        return None

    def sleutel(d):
        return (d.get("Nummer"), d.get("Toevoeging"))

    for soort in ("Brief regering", "Wetgeving", "Begroting", "Verdrag"):
        for z in zaken[soort]:
            m = indiener_min(z)
            if m:
                for d in z["Kamerstukdossier"]:
                    per_dossier[sleutel(d)][m] += 1
    act_min, act_alle = {}, {}  # act_alle: alle ministeries die bij het debat aan tafel zaten

    def hoofdmin(a, mins):
        """Eén ministerie als eerste, met vaste stappen: het begrotingshoofdstuk in de titel, de commissie,
        de commissie van het debat dat hieraan voorafging, de woorden in de titel, en anders de eerste minister op de lijst."""
        t = schoon(a["Onderwerp"])
        h = re.search(r"\(?\d{2} ?\d{3}[- ]\(?([IVXLCABHJKMF]+)\b", t)
        if h and h.group(1) in HOOFDSTUK and "begroting" in t.lower():
            return HOOFDSTUK[h.group(1)]
        if len(mins) == 1:
            return mins[0]
        eigen = van_commissie(a["Voortouwnaam"])
        eerder = van_commissie((voorganger.get(a["Nummer"]) or {}).get("Voortouwnaam"))
        if not mins:
            return eigen or eerder
        for c in (eigen, eerder):
            if c in mins:
                return c
        treffers = sorted((m.start(), o) for o, r in WOORDEN for m in [r.search(t)] if m)
        for _, o in treffers:
            for m in mins:
                if BASIS.get(m) == o:
                    return m
        return mins[0]

    for a in acts:
        mins = list(dict.fromkeys(m for m in (van_functie(x["Functie"]) for x in a["ActiviteitActor"]) if m))
        act_alle[a["Nummer"]] = mins
        act_min[a["Nummer"]] = hoofdmin(a, mins)

    def ministerie(z):
        d = dossier_van(z)
        if d.get("Toevoeging") in HOOFDSTUK and "begroting" in (d.get("Titel") or "").lower():
            return HOOFDSTUK[d["Toevoeging"]]
        m = indiener_min(z)
        if m:
            return m
        for ap in z["Agendapunt"]:
            act = ap.get("Activiteit") or {}
            if act.get("Soort") != "Stemmingen" and act_min.get(act.get("Nummer")):
                return act_min[act["Nummer"]]
        c = per_dossier.get(sleutel(d))
        return c.most_common(1)[0][0] if c else GEEN

    def basis(z, soort):
        d = dossier_van(z)
        m = ministerie(z)
        titel = schoon(z["Onderwerp"] or z["Titel"])
        x = {"n": z["Nummer"], "t": titel, "d": (z["GestartOp"] or "")[:10], "m": m}
        if d.get("Nummer"):
            x["k"] = f"{d['Nummer']}" + (f"-{d['Toevoeging']}" if d.get("Toevoeging") else "")
            if (z.get("Volgnummer") or 0) > 0:
                x["v"] = z["Volgnummer"]  # ondernummer, zoals 36200 nr. 45
        kern = re.sub(r"^(Gewijzigde |Nader gewijzigde )?motie van (het lid|de leden) .+? over ", "", titel, flags=re.I) if soort == "Motie" else titel
        dt = schoon(d.get("Titel"))
        x["o"] = onderwerpen(kern if soort != "Wetgeving" else kern + " " + dt, dt, m)
        return x, d

    nrs = sorted({m.group(1) for a in acts if not act_min.get(a["Nummer"]) for m in [re.search(r"\((\d{5})", a["Onderwerp"] or "")] if m})
    for i in range(0, len(nrs), 15):
        keuze = " or ".join(f"d/Nummer eq {n}" for n in nrs[i:i + 15])
        for z in haal("Zaak", f"Verwijderd eq false and (Soort eq 'Wetgeving' or Soort eq 'Initiatiefwetgeving' or Soort eq 'Begroting') and Kamerstukdossier/any(d: {keuze})", "$select=Id,Nummer&$expand=ZaakActor($select=Functie,Relatie),Kamerstukdossier($select=Nummer,Toevoeging)"):
            m = indiener_min(z)
            for d in z["Kamerstukdossier"]:
                if m:
                    per_dossier[(d["Nummer"], None)][m] += 1
    waarom = json.loads((DATA / "waarom.json").read_text(encoding="utf-8"))["wetten"]
    archief = []
    for soort, kort in (("Wetgeving", "wet"), ("Initiatiefwetgeving", "wet"), ("Begroting", "begroting"), ("Verdrag", "verdrag"), ("Initiatiefnota", "nota")):
        for z in zaken[soort]:
            x, d = basis(z, soort)
            x["s"] = kort
            if soort == "Initiatiefwetgeving":
                x["i"] = 1
            u = uitslag(z["Besluit"])
            if u:
                x["u"] = u
            archief.append(x)
    motie_op = collections.Counter()
    moties = []
    bekend = {a["Nummer"] for a in acts if a["Status"] not in ("Geannuleerd", "Verplaatst") and not a["Besloten"]}
    # Moties die samen op de stemlijst staan ("Moties ingediend bij ...") horen bij hetzelfde debat.
    lijst_debat, lijst_van = collections.defaultdict(set), collections.defaultdict(list)
    for z in zaken["Motie"]:
        x, d = basis(z, "Motie")
        x["u"] = uitslag(z["Besluit"])
        x["_o"] = (re.sub(r"^(Gewijzigde |Nader gewijzigde )?motie van (het lid|de leden) .+? over ", "", x["t"], flags=re.I), schoon(d.get("Titel")))
        x["_vast"] = d.get("Toevoeging") in HOOFDSTUK and "begroting" in (d.get("Titel") or "").lower()
        if z.get("Kabinetsappreciatie"):
            x["p"] = z["Kabinetsappreciatie"]
        ind = [a for a in z["ZaakActor"] if a["Relatie"] == "Indiener"]
        if ind and ind[0]["ActorFractie"]:
            x["f"] = ind[0]["ActorFractie"]
        for ap in z["Agendapunt"]:
            act = ap.get("Activiteit") or {}
            if act.get("Soort") != "Stemmingen" and act.get("Nummer") in bekend and "a" not in x:
                x["a"] = act["Nummer"]
                motie_op[act["Nummer"]] += 1
        for ap in z["Agendapunt"]:
            if (ap.get("Activiteit") or {}).get("Soort") == "Stemmingen":
                lijst_van[x["n"]].append((ap["Id"], schoon(ap.get("Onderwerp"))))
                if "a" in x:
                    lijst_debat[ap["Id"]].add(x["a"])
        moties.append(x)
    telling = collections.Counter()

    def bij(naam):
        m = re.search(r"ingediend (?:bij|tijdens) (.+)$", naam, re.I)
        return m.group(1).strip(" .") if m else ""

    def kern_motie(t):
        return re.sub(r"\s*\(t\.v\.v\..*$", "", re.sub(r"^.*? over ", "", t, count=1)).lower()

    naam_debat = collections.defaultdict(set)
    for x in moties:
        if "a" in x:
            for ap, naam in lijst_van[x["n"]]:
                if bij(naam) and len(lijst_debat[ap]) == 1:
                    naam_debat[bij(naam).lower()].add(x["a"])
    for x in moties:
        if "a" in x:
            telling["direct"] += 1
            continue
        for ap, naam in lijst_van[x["n"]]:
            if len(lijst_debat[ap]) == 1 and re.search(r"ingediend bij", naam, re.I):
                x["a"] = next(iter(lijst_debat[ap]))
                telling["via stemlijst"] += 1
                break
        else:
            m = [y for y in (bij(naam) for _, naam in lijst_van[x["n"]]) if y]
            # Een gewijzigde motie vervangt een eerdere: dezelfde tekst in hetzelfde dossier, of dezelfde naam op een eerdere stemlijst.
            eerder = [y for y in moties if y is not x and y.get("k") == x.get("k") and "a" in y and y["d"] <= x["d"]] if "wijzig" in x["t"][:20].lower() or "gewijz" in x["t"][:20].lower() else []
            best = max(((difflib.SequenceMatcher(None, kern_motie(x["t"]), kern_motie(y["t"])).ratio(), y["a"]) for y in eerder), default=(0, ""))
            zelfde = naam_debat.get(m[0].lower(), set()) if m else set()
            if best[0] >= .8:
                x["a"] = best[1]
                telling["via eerdere versie"] += 1
            elif len(zelfde) == 1:
                x["a"] = next(iter(zelfde))
                telling["via naam"] += 1
            else:
                if m:
                    x["b"] = m[0]
                telling["alleen naam" if m else "onbekend"] += 1
    print("Moties bij een debat:", dict(telling))
    # Het ministerie van een motie volgt uit het debat waar zij bij hoort. Dat weten we pas nu:
    # een gewijzigde motie komt later binnen en staat zelf niet op de agenda van dat debat.
    # Het dossiernummer is alleen een noodgreep, want onder een nummer als 21501-33 vallen meer ministeries.
    for x in moties:
        if x.pop("_vast", None):
            x["mb"] = "begroting"
            ook = [q for q in dict.fromkeys([act_min.get(x.get("a")), *act_alle.get(x.get("a"), [])]) if q and q != x["m"]]
            if ook:
                x["mo"] = ook
        elif x.get("a") and act_min.get(x["a"]):
            m = act_min[x["a"]]
            if m != x["m"]:
                x["m"] = m
                x["o"] = onderwerpen(*x["_o"], m)
            x["mb"] = "debat"
            ook = [q for q in act_alle.get(x["a"], []) if q != m]
            if ook:
                x["mo"] = ook
        else:
            # Geen debat gevonden. Noemt de stemlijst een Europese raad, dan weten we het ministerie alsnog.
            m = next((q for r, q in RAAD if re.search(r, (x.get("b") or "") + " " + x["t"], re.I)), None)
            if m:
                x["m"] = m
                x["o"] = onderwerpen(*x["_o"], m)
            x["mb"] = "raad" if m else "dossier" if x["m"] != GEEN else "geen"
        x.pop("_o", None)
    # Documentnummer erbij, zodat de link meteen bij de brief zelf uitkomt en niet bij een zoekpagina.
    # Nummers van oudere brieven veranderen niet meer: die onthouden we, dan is dit elk uur snel klaar.
    oud = DATA / "brieven.json"
    vast = {y["n"]: y["x"] for y in json.loads(oud.read_text(encoding="utf-8"))["stukken"] if y.get("x")} if oud.exists() else {}
    vanaf = SINDS if len(vast) < 500 else (datetime.date.today() - datetime.timedelta(days=21)).isoformat() + "T00:00:00Z"
    docs = {z["Nummer"]: z["Document"] for z in haal("Zaak", f"Verwijderd eq false and Soort eq 'Brief regering' and GestartOp ge {vanaf}", "$select=Id,Nummer&$expand=Document($select=DocumentNummer,Soort;$filter=Verwijderd eq false)")}
    oudm = DATA / "moties.json"
    vastm = {y["n"]: y["x"] for y in json.loads(oudm.read_text(encoding="utf-8"))["stukken"] if y.get("x")} if oudm.exists() else {}
    vanaf = SINDS if len(vastm) < 500 else (datetime.date.today() - datetime.timedelta(days=21)).isoformat() + "T00:00:00Z"
    for z in haal("Zaak", f"Verwijderd eq false and Soort eq 'Motie' and GestartOp ge {vanaf}", "$select=Id,Nummer&$expand=Document($select=DocumentNummer,Soort;$filter=Verwijderd eq false)"):
        l = [y["DocumentNummer"] for y in z["Document"] if y["Soort"].startswith("Motie") and y["DocumentNummer"]]
        if l:
            vastm[z["Nummer"]] = min(l)
    for x in moties:
        if x["n"] in vastm:
            x["x"] = vastm[x["n"]]
    brieven = []
    for z in zaken["Brief regering"]:
        x = basis(z, "Brief regering")[0]
        # Antwoorden op vragen van een commissie staan in een verslag of een lijst, niet in een losse brief.
        d = next((l for l in ([y["DocumentNummer"] for y in docs.get(z["Nummer"], []) if y["Soort"] == q and y["DocumentNummer"]] for q in ("Brief regering", "Verslag van een schriftelijk overleg", "Lijst van vragen en antwoorden")) if l), None)
        if d:
            x["x"] = min(d)
        elif z["Nummer"] in vast:
            x["x"] = vast[z["Nummer"]]
        brieven.append(x)
    weg = collections.Counter()
    for a in acts:
        if a["Status"] in ("Geannuleerd", "Verplaatst") or a["Besloten"]:
            weg[a["Status"]] += 1
            continue
        t = schoon(a["Onderwerp"]) or a["Soort"]
        m = act_min.get(a["Nummer"]) or GEEN
        rom = re.search(r"\(?\d{5}[- ]\(?([IVXLCABHJKMF]+)\b", t)
        if m == GEEN and rom and rom.group(1) in HOOFDSTUK:
            m = HOOFDSTUK[rom.group(1)]
        nr = re.search(r"\((\d{5})", t)
        if m == GEEN and nr and per_dossier.get((int(nr.group(1)), None)):
            m = per_dossier[(int(nr.group(1)), None)].most_common(1)[0][0]
        x = {"s": "debat", "n": a["Nummer"], "t": t, "d": (a["Datum"] or "")[:10], "m": m, "o": onderwerpen(re.sub(r"\(CD [^)]*\)", "", t), "", m), "v": a["Soort"]}
        ook = [q for q in act_alle.get(a["Nummer"], []) if q != m]
        if ook:
            x["mo"] = ook
        if nr and "begroting" not in t.lower():
            x["k"] = nr.group(1)
            if waarom.get(x["k"], {}).get("k"):
                x["o"] = waarom[x["k"]]["k"]
        if a["Nummer"] in voorganger:
            c = voorganger[a["Nummer"]]
            x["na"] = {"n": c["Nummer"], "t": schoon(c["Onderwerp"]), "d": c["Datum"][:10]}
        if a["Nummer"] in vervolg:
            x["ve"] = vervolg[a["Nummer"]]
        if motie_op[a["Nummer"]]:
            x["c"] = motie_op[a["Nummer"]]
        archief.append(x)

    # 2. Hoe stemden de fracties over wetten?
    stemmen = {}
    besl = haal("Besluit", f"Verwijderd eq false and Agendapunt/Activiteit/Datum ge {SINDS} and (BesluitSoort eq 'Stemmen - aangenomen' or BesluitSoort eq 'Stemmen - verworpen' or BesluitSoort eq 'Stemmen - zonder stemming aannemen') and Zaak/any(z: z/Soort eq 'Wetgeving' or z/Soort eq 'Initiatiefwetgeving')",
                "$select=Id,BesluitSoort,StemmingsSoort&$expand=Zaak($select=Nummer,Soort;$expand=Kamerstukdossier($select=Nummer),ZaakActor($select=Functie,Relatie)),Stemming($select=ActorNaam,ActorFractie,FractieGrootte,Soort)")
    for b in besl:
        voor, tegen = {}, {}
        for s in b["Stemming"]:
            f = s["ActorFractie"] or s["ActorNaam"]
            doel = voor if s["Soort"] == "Voor" else tegen if s["Soort"] == "Tegen" else None
            if doel is None or not f:
                continue
            doel[f] = doel.get(f, 0) + 1 if b["StemmingsSoort"] == "Hoofdelijk" else s["FractieGrootte"]
        for z in b["Zaak"]:
            if z["Soort"] in ("Wetgeving", "Initiatiefwetgeving") and z["Kamerstukdossier"] and "zonder" in b["BesluitSoort"]:
                stemmen.setdefault(str(z["Kamerstukdossier"][0]["Nummer"]), {"voor": {}, "tegen": {}, "uitslag": "aangenomen", "m": indiener_min(z), "z": True})
            elif z["Soort"] in ("Wetgeving", "Initiatiefwetgeving") and z["Kamerstukdossier"] and (voor or tegen):
                stemmen[str(z["Kamerstukdossier"][0]["Nummer"])] = {"voor": voor, "tegen": tegen, "uitslag": "aangenomen" if "aangenomen" in b["BesluitSoort"] else "verworpen", "m": indiener_min(z), "h": b["StemmingsSoort"] == "Hoofdelijk"}

    # 3. Videos van Debat Direct horen bij dezelfde onderwerpen en ministeries.
    kijk = DATA / "terugkijken.json"
    if kijk.exists():
        t = json.loads(kijk.read_text(encoding="utf-8"))
        for d in t["debatten"]:
            c = d["categorie"]
            m = next((mi for w, mi in CATEGORIE if w in c), GEEN)
            d["m"], d["o"] = m, onderwerpen(d["titel"], "", m)
        kijk.write_text(json.dumps(t, ensure_ascii=False, indent=1), encoding="utf-8")

    fout = [k for k, (a, b) in controle.items() if a != b]
    print("Controle:", controle, "| niet getoond:", dict(weg))
    if fout or not moties:
        print("LET OP: aantallen kloppen niet voor", fout, "- oude data blijft staan")
        sys.exit(1)
    kop = {"bron": "Open data Tweede Kamer (CC0)", "bijgewerkt": datetime.date.today().isoformat(), "sinds": BEGIN}
    for naam, lijst in (("archief", archief), ("moties", moties), ("brieven", brieven)):
        lijst.sort(key=lambda x: (x["d"], x["n"]), reverse=True)
        extra = {"controle": controle} if naam == "archief" else {}
        (DATA / f"{naam}.json").write_text(json.dumps({**kop, **extra, "stukken": lijst}, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    (DATA / "stemmen.json").write_text(json.dumps({**kop, "wetten": stemmen}, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")


if __name__ == "__main__":
    main()
