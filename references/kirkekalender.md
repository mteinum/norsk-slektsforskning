# Kirkekalender: kirkelige betegnelser som datoer

`scripts/kirkekalender.py` oversetter betegnelser som «3. Sønd: efter Paaske», «Dom. 24 p. Trin.»
og «Bededag» til datoer etter dansk-norske regler. Verktøyet er deterministisk og bruker bare
standardbiblioteket. Alle regler har en ID (f.eks. `NO_DK.bededag.paaske.v1`) og kilde-ID-er. Både
reglene og kildene vises i utdataene.

Ved flere ulike betegnelser, som «Bededag eller 4. søndag etter påske»,
returnerer verktøyet `Tvetydig` med alternativer og avslutningskode 2.
Synonymer for samme kirkelige dag teller som ett treff.

**Bakgrunn:** «3. søndag etter påske 1791» ble en gang regnet om til en onsdag. Innførselen stod
egentlig under «Bededag», altså store bededag fredag 20.05.1791. 3. søndag etter påske var søndag
15.05.1791. Regn derfor aldri om en kirkelig betegnelse i hodet. Kjør verktøyet, og skriv både
betegnelsen og den beregnede datoen i notatene.

## Bruk

```
python3 scripts/kirkekalender.py 1791 "3. Sønd: efter Paaske"
python3 scripts/kirkekalender.py 1791 "Copuleret 2. Juledag" --kirkeaar   # årstallet er kirkeåret
python3 scripts/kirkekalender.py 1791 "Juledag" --aarstype ukjent         # vis begge tolkninger
python3 scripts/kirkekalender.py --aar 1791 --hele-aaret
python3 scripts/kirkekalender.py --dato 1791-05-20                        # hvilke betegnelser gjelder datoen
python3 scripts/kirkekalender.py 1791 "Bededag" --json
```

Du kan lime inn hele teksten fra kilden. Verktøyet finner betegnelsen inne i teksten og viser hva det
gjenkjente (feltet `gjenkjent`).

**Utdata:** original betegnelse, normalisert betegnelse, dato, ukedag på norsk og kalender
(juliansk/gregoriansk). Før 01.03.1700 vises også den gregorianske ekvivalenten. Videre kommer
kalendergrunnlag, påskedag og påskeregel, historiske regler, kilder med URL og kontrolldato, status,
usikkerhet og alternativer.

**Feltet `grunnlag`** har tre mulige verdier, og de må ikke blandes:

| Verdi | Betydning |
|---|---|
| `utledet fra kirkelig betegnelse` | Datoen er beregnet og står ikke ordrett i kilden. Det er standardverdien. |
| `usikker historisk tolkning` | Regelen for året er uavklart, betegnelsen krever kontekst, eller det finnes flere mulige datoer. |
| `eksplisitt dato i kilden` | Bare ved `--dato`: datoen er oppgitt, og betegnelsene er beregnet ut fra den. |

**Status og avslutningskode:**

| Status | Kode | Betydning |
|---|---|---|
| `entydig` | 0 | Én dato etter en sikker regel. |
| `usikker` | 0 | Verktøyet gir en dato, men viser også alternativer (f.eks. allehelgensdag når 1.11. er en søndag). |
| `avskaffet` | 2 | Dagen ble avskaffet i 1770. Ingen dato, bare alternativer. |
| `Tvetydig` | 2 | Feil med liste over mulige betegnelser (f.eks. «2. Søndag»). |
| `FinnesIkke` | 3 | Betegnelsen er gjenkjent, men dagen finnes ikke det året. |
| `KirkekalenderFeil` | 1 | Ukjent betegnelse eller ugyldig dato. Ingen dato og ikke noe forslag. |

**Registrering i data:** Oppgi betegnelsen slik den står, og den utledede datoen som tolkning, f.eks.
«Bededag 1791 [= fredag 20.05.1791, utledet]». En utledet dato er en tolkning (T) av en samtidig
kilde, ikke en eksplisitt dato i kilden.

## Arkitektur

- `KILDER`: kilde-ID → (tittel, URL). Alle er kontrollert 2026-12-18.
- `Regelsett`: grunnklasse. `NO_DK` gjelder Danmark-Norge til 1814 og Norge etter 1814. Reglene står
  i `NO_DK.REGLER` med ID, tekst, kilder og sikkerhet (`sikker`, `sannsynlig`, `usikker`). En endret
  regel får en ny versjon (`.v2`). Den gamle versjonen slettes ikke.
- `SE` er reservert, men ikke implementert. Svensk kalender (1700–1712, overgangen 1753) og svensk
  påske 1740–1844 avviker fra Danmark-Norge (van Gent). SE skal få egne kildebelagte regler. Bland
  aldri reglene for de to landene.
- Funksjoner: `paaske(aar)` på regelsettet, `oppslag(aar, tekst)`, `hele_aaret(aar)`,
  `for_dato("ÅÅÅÅ-MM-DD")` og `tolk(tekst)`.
- Datoer regnes som juliansk dagnummer (JDN). Den sivile kalenderen avgjør visningen: til og med
  18.02.1700 juliansk, fra 01.03.1700 gregoriansk.

## Reglene og kildene

### Kalender (NO_DK.kalender.v1), sikker
Danmark-Norge brukte juliansk kalender til og med søndag 18. februar 1700. Neste dag ble skrevet
mandag 1. mars 1700. Det ble hoppet over elleve dager, fordi 1700 var skuddår i juliansk kalender.
- Lex.dk, Chr. Marinus Taisbak, «den gregorianske kalender»:
  https://lex.dk/den_gregorianske_kalender. Belegger datoene, ukedagene og at reformen fulgte
  forslaget fra Erhard Weigel og de protestantiske riksstatene.
- van Gent: https://webspace.science.uu.nl/~gent0113/easter/easter_text3b.htm. Belegger «deleting ten
  days between February 18 and March 1, 1700» for den forbedrede kalenderen.

### Påske
| Regel | Periode | Innhold | Sikkerhet |
|---|---|---|---|
| `NO_DK.paaske.juliansk.v1` | før 1700 | Juliansk (dionysisk) computus | sikker |
| `NO_DK.paaske.forbedret.v1` | 1700–1775 | Forbedret kalender med astronomisk påske. Påskedagen var den samme som den gregorianske i kongeriket, utenom 1744 (i 1724 avvek bare hertugdømmene). I 1700 falt astronomisk påske (4.4.) på jødisk påske og ble flyttet til 11.4., som er den gregorianske datoen. | sikker |
| `NO_DK.paaske.1744.v1` | 1744 | Påskedag 29.03.1744. Gregoriansk ville vært 05.04. | sikker |
| `NO_DK.paaske.1724.v2` | 1724 | Påskedag 16.04.1724 i kongeriket Danmark-Norge (= gregoriansk); hertugdømmene 09.04.1724. | sannsynlig |
| `NO_DK.paaske.gregoriansk.v1` | fra 1776 | Gregoriansk computus | sikker |

Kilder:
- van Gent, «Anomalous Easter dates in the 18th/19th Century» (Universiteit Utrecht):
  https://webspace.science.uu.nl/~gent0113/easter/easter_text3b.htm. Tabell 1 gir astronomisk og
  gregoriansk påske 1700–1900. Tabell 2 viser hvem som fulgte avvikene: Danmark «Yes» for 1724 og 1744,
  «–» for 1802, 1805, 1818, 1825, 1829 og 1845. Tabellen belegger også at 1700, 1778 og 1798 ble
  flyttet etter regelen om jødisk påske (15. nisan), så de avvek ikke.
- Wikipedia, «Date of Easter»: https://en.wikipedia.org/wiki/Date_of_Easter. Viser til Ginzel,
  *Handbuch der mathematischen und technischen Chronologie* III (1914), s. 274–275: Danmark og de
  protestantiske riksstatene gikk over til gregoriansk påske i 1776.
- Claus Fabricius, «Derfor falder påsken ikke altid som den skal», Ingeniøren (2008, publisert på nytt
  2019): https://ing.dk/artikel/derfor-falder-paasken-ikke-altid-som-den-skal. Belegger at man i 1700
  fulgte den katolske påsken og i 1744 den nye regelen, men skriver om 1724 at «holdt vi alligevel påske
  samtidig med katolikkene».

- Jens Peter Søltoft, *Teknisk rapport om dato- og tidsberegninger*, Datalogisk Institutt, Københavns
  Universitet, teknisk rapport 05/02 (2005):
  https://di.ku.dk/forskning/Publikationer/tekniske_rapporter/tekniske-rapporter-2005/05-02.pdf. S. 12–13:
  «1724 fulgte kongeriget katolikkerne, mens hertugdømmerne fejrede påsken 1 uge tidligere, 1744 fejrede hele
  monarkiet påsken 1 uge før katolikkerne. Først i 1776 indførtes den gregorianske påskedagsberegning». Algoritme 11
  (s. 53) korrigerer derfor bare 1744 for Danmark-Norge, og 1724 bare for hertugdømmene.

**1724 (avklart 18.12.2026, versjon 2 av regelen):** Søltoft og Ingeniøren sier begge at kongeriket holdt påske
16. april, samme dag som katolikkene. Søltoft forklarer van Gents 9. april: den datoen gjaldt hertugdømmene
(Slesvig-Holstein). Verktøyet gir nå 16.04.1724 for Danmark-Norge (regel `NO_DK.paaske.1724.v2`, sikkerhet
`sannsynlig`). Ikke kontrollert mot en samtidig norsk kirkebok eller almanakk (ingen almanakk for 1724 funnet i
Nasjonalbiblioteket). En kirkebok med både dato og søndagsnavn rundt påsken 1724 vil kunne bekrefte det.
Den tidligere regelen (`NO_DK.paaske.1724.v1`, 09.04.1724 med status usikker) er erstattet.

**Ikke fulgt:** Ett søkeresultat påstod at Danmark brukte astronomisk påske til 1844. Det er trolig en
sammenblanding med Sverige (1740–1844). Både van Gent (tabell 2) og Ginzel (via Wikipedia) går mot
påstanden.

### Påskeavhengige dager (NO_DK.paaskefest.v1), sikker
Septuagesima −63, sexagesima −56, fastelavn (quinquagesima, esto mihi) −49, 1.–5. søndag i fasten
(invocavit, reminiscere, oculi, laetare, judica) −42/−35/−28/−21/−14, palmesøndag −7, skjærtorsdag
−3, langfredag −2, 2. påskedag +1, 3. påskedag +2, 1.–5. søndag etter påske (quasimodogeniti,
misericordia domini, jubilate, cantate, rogate) +7 til +35, Kristi himmelfartsdag +39, søndag etter
Kristi himmelfart (exaudi, 6. s. e. påske) +42, pinsedag +49, 2. og 3. pinsedag +50/+51, trinitatis
+56.
- van Gent, «Christian Feast Days Dependent on Easter Sunday»:
  https://webspace.science.uu.nl/~gent0113/easter/easter_text2b.htm

### Søndager etter trinitatis (NO_DK.trinitatis.v1), sikker
Søndagene nummereres fra trinitatis med 7 dager per søndag, fram til 1. søndag i advent. Antallet
varierer fra 22 til 27. En søndag som ville falle på eller etter 1. søndag i advent, finnes ikke det
året. Da gir verktøyet `FinnesIkke` og oppgir hvor mange søndager året har. Den norske kirke brukte
betegnelsen «etter trinitatis» fram til 1977.
- Norsk historisk leksikon, «Trinitatis»: https://lokalhistoriewiki.no/wiki/Leksikon:Trinitatis
- van Gent (lenka over) for nummereringen. Lokalhistoriewiki, «Trinitatis», for endringen i 1977:
  https://lokalhistoriewiki.no/wiki/Trinitatis

### Advent og kirkeår (NO_DK.advent.v1, NO_DK.kirkeaar.v1)
1. søndag i advent er søndagen nærmest 30. november (27.11.–3.12.), og kirkeåret begynner den dagen.
- SNL, «helligdag»: https://snl.no/helligdag. SNL, «kirkeår» (Merete Thomassen): https://snl.no/kirke%C3%A5r
- **Sannsynlig, ikke regel:** Mange kirkebøker er ført etter kirkeår. En innførsel fra advent eller
  jul under årstallet N kan da høre til kalenderåret N−1. Verktøyet tolker årstallet som kalenderår
  hvis ikke `--kirkeaar` er gitt, og viser alltid den andre tolkningen som merknad. Med
  `--aarstype ukjent` blir tolkningen et alternativ med status `usikker`.

### Helligtrekonger og nyttår (NO_DK.epifani.v1), sannsynlig
Søndagene etter helligtrekonger begynner med første søndag etter 6. januar og fortsetter fram til
septuagesima. Det blir 1–6 søndager. «Søndag efter Nytaar» er en søndag mellom 2. og 5. januar og
finnes ikke alle år. Nummereringen etter 1770 er ikke kontrollert i forordningen, siden
helligtrekongersdag da ble avskaffet. Regelen er derfor merket `sannsynlig`.

### Helligdagsreformen 1770 (NO_DK.helligdager1770.v1), sikker
Forordningen av 26.10.1770 skulle gjelde «fra neste Advents Søndag», det vil si 02.12.1770. Disse
dagene ble avskaffet: 3. juledag, 3. påskedag, 3. pinsedag, helligtrekongersdag, kyndelsmesse (Maria
renselsesdag), sankthansdag, Maria besøkelsesdag, mikkelsdag og allehelgensdag. Tekstene for
allehelgensdag ble flyttet til første søndag etter 1. november. Maria budskapsdag ble flyttet til
5. søndag i fasten. Store bededag ble beholdt.
- da.wikipedia, «Helligdagsreformen af 1770»:
  https://da.wikipedia.org/wiki/Helligdagsreformen_af_1770. Viser til forordningsteksten i Schou,
  *Forordninger* V (1777), s. 115.
- SNL, «Marimesse om våren» (Audun Dybdahl): https://snl.no/Marimesse_om_v%C3%A5ren. 25. mars var
  helligdag i Norge «frem til helligdagsreduksjonen ble gjennomført med virkning fra 1. januar 1771».
  Det bekrefter at reformen gjaldt Norge.
- Ett eldre dansk oppslagsverk (OCR, https://www.kb.dk/e-mat/dod/130019454194.pdf, for stort til å
  lastes ned i sin helhet) har samme liste, ifølge søkeresultatet.

Etter reformen gir en avskaffet betegnelse status `avskaffet`. Verktøyet gir ingen dato, bare den
tradisjonelle kalenderdatoen som alternativ. I kildene kan betegnelsen være et dagnavn, f.eks.
mikkelsdag som termin, eller vise til en gudstjeneste som presten holdt likevel. Det må avgjøres ut
fra kilden.

**Uavklart:** Verktøyet bruker ikrafttredelsen 02.12.1770, mens SNL oppgir 01.01.1771. Bare
3. juledag 1770 (27.12.1770) berøres av forskjellen. Den får status `avskaffet` med en egen
usikkerhetsmerknad.

### Maria budskapsdag
- Før reformen: 25. mars (`NO_DK.fast.v1`). **Uavklart:** Det er ikke funnet noen regel for flytting
  når dagen falt i den stille uke eller påskehelgen. Verktøyet gir da 25. mars med status `usikker`.
- 1771 og senere: 5. søndag i fasten, judica (da.wikipedia om forordningen).
- I dag: søndagen mellom 22. og 28. mars. Er den palmesøndag eller påskedag, brukes 5. søndag i
  fasten (SNL). **Uavklart:** Året Norge tok i bruk den nye regelen, er ikke funnet
  (`NO_DK.mariabudskap.moderne.v1`). Fra 1900 viser verktøyet den moderne datoen som alternativ når
  de to reglene gir ulik dato.

### Allehelgensdag
- Før reformen: 1. november.
- 1771 og senere: første søndag etter 1. november. **Uavklart:** Hvis 1. november er en søndag, er det
  ikke avklart om den dagen regnes med. Verktøyet gir da 8. november med status `usikker` og
  1. november som alternativ.
- I dag: første søndag i november (SNL, «allehelgensdag»: https://snl.no/allehelgensdag). Året
  regelen ble innført i Norge, er ikke funnet (`NO_DK.allehelgen.moderne.v1`).

### Store bededag og bededager
| Regel | Periode | Dag | Sikkerhet |
|---|---|---|---|
| — | før 1686 | Ingen årlig bededag. Ukentlige bededager (onsdag/fredag; fra 1626 fredag i byene, første onsdag i måneden på landet) og ekstraordinære bededager som ble utlyst. | Kan ikke beregnes. Verktøyet gir `FinnesIkke`. |
| `NO_DK.bededag.1686.v1` | 1686 | Forordning 27.03.1686: fjerde fredag etter trinitatis, 25. juni (juliansk). Verktøyet gir samme dato når det regner fra påsken. | sikker |
| `NO_DK.bededag.paaske.v1` | 1687–1915 | Fjerde fredag etter påske (påskedag + 26) | sikker |
| `NO_DK.bededag.1916.v1` | 1916–1950 | Fredag før allehelgensdag. Beregnet som fredag før første søndag i november. | **usikker** |
| `NO_DK.bededag.1951.v1` | fra 1951 | Bots- og bededag siste søndag i oktober | sikker |

- Norsk historisk leksikon, «Bededager»: https://lokalhistoriewiki.no/wiki/Leksikon:Bededager.
  Belegger alle periodene og bededagene før 1686.
- no.wikipedia, «Store bededag»: https://no.wikipedia.org/wiki/Store_bededag. Bededagen ble flyttet
  ved kgl. res. 1916 og i 1950 lagt til søndag før allehelgensdag, som er samme søndag som siste søndag
  i oktober.
- SNL, «helligdag»: https://snl.no/helligdag. Bots- og bededag ble avskaffet som helligdag i 1950.
- Lokalhistoriewiki, «Bededag»: https://lokalhistoriewiki.no/wiki/Bededag. Samme periodeinndeling.
- Dagens danske regel (Store bededag ble avskaffet som helligdag fra 2024) gjelder ikke Norge og er
  ikke brukt.

**Uavklart, 1916–1950:** Det er ikke kontrollert i lovteksten hvilken allehelgensdag
(1. november eller søndagen) som var utgangspunktet.

## Lokale avvik og kildekritiske forbehold
Disse punktene er metodiske forbehold, ikke kildebelagte regler. Verktøyet kan ikke oppdage dem.
- **Gudstjenestedag og hendelsesdag:** Dåp, vielse og begravelse ble ofte ført under overskriften for
  gudstjenesten (søndag eller helligdag), ikke på den dagen hendelsen skjedde. Hjemmedåp og begravelse
  på hverdager kan være ført under nærmeste kirkedag. Den beregnede datoen er dagen for
  *betegnelsen*, ikke nødvendigvis dagen for hendelsen.
- **Annekskirker:** Presten holdt gudstjeneste i annekskirkene etter tur. En innførsel kan være
  datert etter gudstjenestedagen på anneksstedet, og den kan være ført inn senere i hovedboka.
- **Kirkeår og kalenderår:** Se over. Kontroller hvor protokollen skifter år.
- **Avskaffede dager etter 1770:** Enkelte prester holdt gudstjenester på avskaffede dager i protest
  (da.wikipedia nevner et eksempel fra Nord-Norge). Folkelige dagnavn som sankthans og mikkelsdag
  levde videre som datoer.
- **Feilføring:** En kirkebok kan ha feil søndagsnummer. Sammenlign med datoer i nabooppføringene.
  Når en eksplisitt dato og en betegnelse ikke stemmer overens, skal begge registreres.

## Testdatoer og uavhengige kilder
`tests/test_kirkekalender.py` (31 tester) kontrollerer:

| Kontroll | Forventet | Uavhengig kilde |
|---|---|---|
| Påske 1600, 1603, 1611, 1614 (juliansk) | 23.03., 24.04., 24.03., 24.04. | Casebooks Project, Cambridge UL (gammel stil): https://casebooks.lib.cam.ac.uk/using-the-casebooks/dates-and-holy-days |
| Påske 1724, 1744, 1776, 1790, 1791, 1818, 1886, 1900, 1943, 2000, 2024 (gregoriansk) | 16.04.\*, 05.04.\*, 07.04., 04.04., 24.04., 22.03., 25.04., 15.04., 25.04., 23.04., 31.03. | U.S. Census Bureau: https://www.census.gov/data/software/x13as/genhol/easter-dates-frequency.html |
| Påske 1700 / 1724 / 1744 i Danmark-Norge | 11.04. / 16.04. / 29.03. | Søltoft (KU 05/02); van Gent, tabell 1–2; Ingeniøren |
| 18.02.1700 søndag (juliansk), 01.03.1700 mandag | — | Lex.dk |
| 19.–29.02.1700 finnes ikke | feil | Lex.dk, van Gent |
| Store bededag 1686 | fredag 25.06.1686 (juliansk) | Norsk historisk leksikon |
| Påskedag, 3. s. e. påske, store bededag og 4. s. e. påske 1791 | 24.04., 15.05., 20.05. (fredag), 22.05. | utledet av påskedatoen (Census) og reglene over |
| 24. s. e. trinitatis 1790, 2. juledag 1790 | 14.11.1790, 26.12.1790 | utledet (påske 04.04.1790, Census) |
| 27. s. e. trinitatis 1818 finnes (22.11.); 1791 har bare 22 søndager etter trinitatis | | utledet |
| Ukedager | | Pythons `datetime` (proleptisk gregoriansk) |

\* gregoriansk beregning. Danmark-Norge brukte 16.04.1724 (= gregoriansk; hertugdømmene 09.04.) og 29.03.1744.

Testene dekker også parsing av mer enn 40 historiske skrivemåter, tvetydighet («2. Søndag»), ukjent
betegnelse, avskaffede dager, kirkeår, `--dato`, `--hele-aaret`, JSON og at alle regler viser til
kjente kilde-ID-er.

## Ikke støttet ennå
- Svensk regelsett (`SE`).
- «Søndag mellem Jul og Nytaar», imbredager og helgendager utover dem som er nevnt. Verktøyet gir
  `KirkekalenderFeil`, ikke en gjetning.
- Betegnelser fra tekstrekkene etter 1977 («n. søndag i påsketiden», «n. søndag i treenighetstiden»).
