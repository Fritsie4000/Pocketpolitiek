# Creatieve keuzes

Pocketpolitiek is gemaakt met hulp van AI (Claude van Anthropic). De oprichter bepaalde het
idee, de richting en de vorm. Dit overzicht legt die keuzes vast. De geschiedenis van alle
wijzigingen staat in Git.

- **Concept:** een laagdrempelige site over het parlement, zonder nieuws van de dag, zonder account en niet-commercieel.
- **Naam en slogan:** Pocketpolitiek, aan elkaar, met "Den Haag in je broekzak".
- **Logo:** elf Kamerzetels die uit een broekzak komen. Gekozen uit meerdere ontwerpen: de zetels van het eerste logo met de zakvorm van een later ontwerp, zonder stiksels.
- **Stijl:** diepgroen met crème en zalm, gekozen uit drie teststijlen. Vierkante blokken met een eigen, herkenbaar icoon per onderwerp, in plaats van een ambtelijke lijst.
- **Indeling:** twee routes, op onderwerp en per ministerie. Eigen onderwerpen kiezen. Een aparte pagina Parlement en een pagina Over ons.
- **Inhoud:** wetten in gewone taal, met de reden, de weg langs beide Kamers en het stemgedrag per partij.
- **Weekoverzicht:** nieuwswaardig, maar alleen op basis van officiële bronnen en vaste regels.
- **Tekst:** de aanleiding (druk leven, werk, kinderen) komt van de oprichter.
- **Symbolen:** een halfrond met zetels voor Politiek en bestuur (eerst de voorzittershamer, maar die leest als een rechtbank), een politieauto voor Veiligheid, de weegschaal alleen voor recht en het ministerie van Justitie en Veiligheid. Bij gevoelige onderwerpen, zoals abortus, een neutraal beeld. Geen icoon lijkt op een partijlogo.

## 22 december 2026, nacht: verbanden, beide kanten en rust
- Elke motie toont het debat waarin hij is ingediend. Bron: de agenda en de stemlijst van de Tweede Kamer.
- Elk tweeminutendebat is gekoppeld aan het commissiedebat waar het op volgt, in twee richtingen. Bron: de datum die de Tweede Kamer zelf in de titel zet, plus de naam van het debat. Bij twijfel koppelen we niet.
- Details openen in een echt dialoogvenster. De pagina erachter beweegt niet en is gedimd.
- Je verlaat de site nooit ongemerkt: elke link naar buiten heeft een pijltje, noemt de bestemming en opent een nieuw tabblad. Video's openen eerst op onze eigen site.
- Argumenten voor en tegen: per wet evenveel aan beide kanten, uit de officiële debatverslagen, met partij erbij.
- Stem mee: argumenten eerst zonder partijnaam. Geen stemadvies, geen score per partij, de keuze wordt niet bewaard.

## 23 december 2026
- Alles vanaf 3 juli 2026, het begin van het zomerreces. Ook wetten die zonder stemming zijn aangenomen (hamerstukken) tellen mee.
- De homepage is gelaagd: eerst een zin over de week, dan een verhaal, dan hoogtepunten. Cijfers staan uitgeklapt eronder.
- Zoeken gaat door de volledige tekst van moties, Kamerbrieven en toelichtingen bij wetten. Het zoekregister staat in kleine stukjes op de site, zonder betaalde dienst.
- We zeggen coalitie als het om zetels gaat, en kabinet als het om ministers en staatssecretarissen gaat.

## 23 december 2026: openingsfilm en onderwerp Natuur
- Home opent met een film van volle schermen. 150 lichtjes, voor elk Tweede Kamerlid een, vormen de zaal, daarna ringen bij de weekcijfers en twee groepen bij een stemming (voor en tegen).
- Eigen ontwerp, getekend op een canvas. Geen video, geen bibliotheek. Scrollen blijft gewoon scrollen.
- Wie op het apparaat minder beweging instelt, krijgt een stilstaand beeld.
- Natuur en water is een eigen onderwerp: natuur, stikstof, klimaatadaptatie, droogte, dijken, drinkwater en waterkwaliteit.

## 23 december 2026: de Hofvijver, de knikkers, dag en nacht
- Deze stijl vervangt het groen en de openingsfilm. De oprichter koos hem na drie rondes met negen ontwerpen.
- Home opent met de zin "Wat doet Den Haag met mijn huur?". Je wisselt het woord; bij elk woord hoort de nieuwste wet die erover gaat.
- Eigen tekening van het uitzicht over de Hofvijver, in de echte volgorde: Mauritshuis, Torentje, Binnenhof met de Ridderzaal. Geen foto en geen beeld van anderen.
- Bij elke stemming liggen er knikkers: elk Tweede Kamerlid is er een. Blauw is voor, oranje is tegen. De aantallen en partijen staan er altijd in tekst bij.
- Dag- en nachtweergave: volgt het apparaat, tot je zelf kiest. De keuze blijft alleen op dit apparaat.
- Zonder grafische versnelling tekent de site hetzelfde uitzicht op een tweede manier.
- Bewegend beeld draait alleen op een computer. Telefoon, tablet en wie minder beweging wil, krijgen een stilstaand beeld.

## Nacht van 23 december 2026

- **Kop voor ons samen.** "Wat besluit Den Haag over onze huizen, zorg, scholen": niet mijn geld, maar wat we delen.
- **Twee vaste vragen bij elke wet.** Wat verandert er? En: wat merk jij ervan? Bij een voorstel: "als dit doorgaat" en "zou". Alle teksten staan in data/waarom.json (v en j) en worden door een mens nagelezen.
- **We tellen vanaf 23 februari 2026,** de start van het kabinet-Jetten.
- **Voorstellen van Kamerleden** vervangt "Overig".
- **Den Haag in 1 minuut.** De week in zes beelden, met dezelfde vaste regels als het weekoverzicht. Pauze, terug en sluiten zijn altijd zichtbaar. Bij minder beweging staat hij stil.
- **Partijen lichten op.** Kies een partij bij een stemming en haar zetels komen omhoog.
- **Eigen pagina en deelplaatje per wet.** scripts/kaarten.py maakt ze elk uur bij, zonder AI. Bij de lancering: APP, PAD en ROBOTS bovenin aanpassen.
- **Bron en blok voor anderen.** Beeld downloaden, bron kopieren, of een blok in een artikel zetten dat bijgewerkt blijft.
- **App zonder app store.** app.webmanifest en sw.js. Altijd eerst het nieuwste van internet, zonder internet de laatst opgeslagen versie.

## 25 december 2026: de editie

- **Home is een editie van hooguit zes pagina's** en daarna ben je klaar. Vaste volgorde: in het kort, het besluit, voor en tegen, de stemming, de Eerste Kamer, straks. Gekozen met vaste regels, niet op mening. In een dunne week zijn het er minder.
- **Per vergaderweek, niet per dag.** Zo blijven we weg van de waan van de dag. Elke editie heeft een vast adres: /editie/<maandag>/.
- **Rust.** Eén kleurvlak voor de cijfers en het einde, verder wit. Vervallen: Den Haag in 1 minuut, het weekblok, de rijen op home.
- **Voor jou** (eerst: Zoeken) is een eigen pagina met zoekveld, filters, jouw onderwerpen, gevolgde wetten en stem mee. De zin "Wat besluit Den Haag over..." is daar het zoekveld.
- **Meer** bevat alles wat je niet elke dag nodig hebt: eerdere edities, weergave, app, over ons, bronnen.
- **Wetten volgen** kan zonder account; de lijst blijft op het apparaat.
- **Verversen:** vier kansen per uur, overslaan als het korter dan 50 minuten geleden is. GitHub slaat geplande rondes soms over.
- **Gebruik door anderen:** teksten en beelden zijn gratis te gebruiken met naamsvermelding.

## 25 december 2026: Lijn
- De oprichter koos uit drie nieuwe ontwerpen de stijl Lijn: gebroken wit, donkergrijs als nachtmodus, overal dezelfde dunne lijn, geen ronde hoeken en een rood accent.
- Iconen zijn dunne lijntekeningen met een klein onderdeel in rood. De Hofvijver en de knikkers zijn vervallen.
- Een stemming ziet eruit als de zaal: 150 stoelen in een halve kring. Kies een partij en haar stoelen lichten op.
- De zetels in de broekzak blijven het logo, maar alleen bovenin en als app-icoon.
- Navigatie zoals mensen die van apps als Instagram kennen: elke knop onderin onthoudt je plek, nog eens tikken brengt je naar het begin, een pijl of een veeg naar rechts gaat een stap terug.
- Home kiest onderwerpen op wat mensen ervan merken, met de reden erbij. AI stelt voor, een mens beslist.

## 25 december 2026, later: Kleurstaal
- Na het zien van Lijn in de echte app koos de oprichter toch voor Kleurstaal: Lijn was strakker, maar niet duidelijker.
- Elk onderwerp heeft een eigen kleurvlak met een gevuld pictogram. Het belangrijkste onderwerp van de week staat groot op kobaltblauw.
- Teksten staan op witte kaarten met ronde hoeken. De nachtmodus is donkerblauw. Blauw is voor, oranje is tegen.
- De zaal bij stemmingen, de navigatie en het logo met de zetels in de broekzak blijven. Lettertype: Onest.

## 25 december 2026: afkortingen
- In onze eigen teksten schrijven we een afkorting voluit, met de afkorting tussen haakjes. In titels gebruiken we alleen bekende afkortingen, zoals mbo.
- Titels en moties van de Tweede Kamer veranderen we niet. Daar staat een stippellijn onder de afkorting: tik voor de betekenis, tik nog eens om te sluiten.
- Alle betekenissen staan in data/afkortingen.json en op de pagina Parlement. Weten we de betekenis niet zeker, dan staat de afkorting er niet in.

## 26 december 2026: doelgroep, voortraject en controle
- Doelgroep: iedereen die wil weten wat er speelt, en mensen die het voor hun werk moeten weten (ambtenaren, beleidsmakers, advocaten, lobbyisten, journalisten, studenten). Eén app voor beide, dezelfde gewone taal. Professionals krijgen diepte: Kamernummer, letterlijke tekst, voortraject en bron.
- Voortraject: ingeklapt onder "Wat ging eraan vooraf?". Alleen wat letterlijk in de stukken staat (scripts/voortraject.py). Niet zeker? Dan staat het er niet.
- "Ingediend" is de datum op het stuk zelf. De registratiedatum van de Tweede Kamer liep soms weken achter.
- Een los gegevensbestand dat niet laadt, mag de app niet stilleggen. Een pagina mag alleen verbinding maken met de eigen site (Content-Security-Policy). Bij Cloudflare Web Analytics moet die regel worden aangepast.

## 26 december 2026: Blokken
- Na het terugzien van alle ontwerpen koos de oprichter voor Blokken, het tweede voorstel van 25 december.
- Home is een muur van affiches: elke wet een kleurvlak met een eigen tekening. De leespagina krijgt dezelfde kleur, de tekst staat op lichte kaarten.
- 69 eigen tekeningen in vlakke vormen vervangen de iconen van Phosphor. Elke tekening heeft een vaste kleur, dus een onderwerp ziet er overal hetzelfde uit.
- Donkergroen is voor, rood is tegen. Ze verschillen ook sterk in helderheid, zodat kleurenblinden ze uit elkaar houden. De aantallen staan er altijd in tekst bij.
- Lettertype: Schibsted Grotesk. Het logo blijft: de zetels rood en geel, de broekzak groen.
- Terug naar Kleurstaal kan altijd: commit 66297419.

## 26 december 2026: Test je kennis en de drievoudige controle

- **Pagina 6 van de weekeditie is een quiz**, de Fun fact schuift naar 7. Vier stellingen, een per onderwerp: waar of onzin? Alles op één pagina, geen tijd, geen account, niets wordt opgeslagen.
- **Het antwoord staat op pagina 2 tot en met 5**, zonder iets open te klappen. Niet letterlijk in een titel (te makkelijk), en je hoeft er niet naar te graven.
- We vragen wat er verandert of besloten is, nooit wie gelijk heeft of welke partij wat vond. Onware stellingen verzinnen we zelf; een uitspraak van een politicus noemen we nooit onzin.
- Bij elke stelling hoort de zin waar het antwoord staat (`bron` in data/keuze.json). Staat die zin er niet meer, dan laat de app de stelling weg. Met minder dan drie stellingen verschijnt de quiz niet.
- **Drievoudige controle, altijd:** 1. het voorstel en de toelichting; 2. alle nota's van wijziging en aangenomen amendementen; 3. onze zinnen en getallen opnieuw naast het stuk.
- Aanleiding: onze uitleg bij het Belastingplan zei dat de aftrek van zorgkosten verdween. De derde nota van wijziging had dat teruggedraaid. Daarop zijn alle 84 gewijzigde wetten met uitleg nagelopen en 8 uitleggen verbeterd.
- `scripts/toets_uitleg.py` draait bij elke verversing. Is een wet na onze uitleg gewijzigd, dan waarschuwt de app de lezer tot de uitleg is nagelezen.
- Het label naast het logo heet nu bèta.
- **Bezoekers tellen** kan met Cloudflare Web Analytics (meting.js, een schakelaar: leeg is uit). De privacypagina leest dezelfde schakelaar, dus de tekst klopt altijd. Bladeren, zoeken en meestemmen worden niet geteld. Wie in de browser aangeeft niet gevolgd te willen worden, telt niet mee.
- **Lettertype in losse bestanden per dikte** (400 tot 800). Het variabele bestand toonde op een iPhone alle tekst even dun. Dat bestand blijft alleen nodig voor scripts/kaarten.py.
- **Geparkeerd, op de radar:** link naar bipolariteit.org bij debatten, een pagina over onze eigen controles, en vanuit een argument naar het moment in de video. Pas bouwen na akkoord.
