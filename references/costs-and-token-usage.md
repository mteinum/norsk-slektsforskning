# Kostnader og tokenbruk (teknisk fordypning)

Kort introduksjon: [README, «Hva koster det å bruke denne skillen?»](../README.md#hva-koster-det-å-bruke-denne-skillen).

Kildene er Anthropics og Claude Codes egen dokumentasjon, kontrollert 18.12.2026:
[API-priser](https://platform.claude.com/docs/en/about-claude/pricing) (kontrollert på nytt 25.12.2026),
[prompt caching](https://platform.claude.com/docs/en/build-with-claude/prompt-caching),
[bilder (vision)](https://platform.claude.com/docs/en/build-with-claude/vision),
[Claude Code: kostnader](https://code.claude.com/docs/en/costs),
[CLI-referanse](https://code.claude.com/docs/en/cli-reference) og
[abonnementspriser](https://claude.com/pricing). Priser og abonnementsvilkår kan endre seg; sjekk kildene.

## 1. Tre ulike ting som ofte blandes

| Begrep | Hva det er | Hvor du ser det |
|---|---|---|
| **Tokenmengde** | Hvor mye tekst og bilde modellen har behandlet (input, cache, output) | Transkripsjonene, `/usage`, `agentbruk.py` |
| **Kontekstvindu** | Hvor mye én forespørsel kan inneholde (f.eks. 1 million tokens) | Modelldokumentasjonen. Sier ingenting om pris eller kvote |
| **Brukskvote på abonnement** | Hvor mye du kan bruke i et tidsrom på Pro/Max/Ultra/Team | Bruksstolpene i `/usage`. Anthropic publiserer ikke en omregning fra tokens til prosent av kvoten |
| **Beregnet kostnad** | Tokenmengde × API-listepris | `/usage` («Estimated cost»), `agentbruk.py` |

På Pro, Max og Ultra er `Estimated cost` i `/usage` **ikke regningen din** (Claude Code-dokumentasjonen). Den er et
lokalt beregnet listepris-estimat. Faktisk belastning følger abonnementet og eventuelle usage credits.

## 2. Tokenkategorier

| Kategori | Felt i transkripsjonen | Pris (Opus 5.5 og 5.6 / Sonnet 5.5 og 5.6, USD per million) |
|---|---|---|
| Ny input | `input_tokens` | 4 / 2 |
| Cache-skriving, 5 minutter | `cache_creation.ephemeral_5m_input_tokens` | 5 / 2,50 |
| Cache-skriving, 1 time | `cache_creation.ephemeral_1h_input_tokens` | 8 / 4 |
| Cache-lesing | `cache_read_input_tokens` | 0,20 / 0,10 |
| Output (inkl. tenking) | `output_tokens` | 20 / 10 |

Fullstendige priser og kilde: `scripts/priser/anthropic-2026-12-25.json`. Ikke med i verktøyets estimat: fast mode,
US-only inference (1,1 ×), batch-rabatt, verktøyavgifter (web search o.l.) og Haikus høyere sats over 100 000 tokens.

**Prompt caching:** Når samme begynnelse av en forespørsel (systemtekst, verktøy, tidligere samtale, bilder) sendes
på nytt, kan den leses fra cache. Første gang skrives den til cache (cache creation, litt dyrere enn vanlig input),
senere leses den (cache read, mye billigere). En agent som jobber i 100 runder, sender hele den voksende samtalen i hver
runde. Derfor dominerer cache read ofte tokenmengden, mens cache creation og output ofte dominerer kostnaden.

**Observert cache-varighet (desember 2026):** underagenter startet med Agent-verktøyet skrev 5-minutters cache;
hovedøkta og `claude -p` skrev 1-times cache. Les feltet i stedet for å anta. Uten feltet viser `agentbruk.py` et
intervall (lav = 5 min, høy = 1 t).

## 3. Bilder

Et bilde koster ⌈bredde / 28⌉ × ⌈høyde / 28⌉ visuelle tokens. Modeller fra Claude 4.7 skalerer ned til høyst
2 576 px langside og 4 784 tokens. Et kirkeboksoppslag i høy oppløsning koster derfor opptil ca. 4 800 tokens hver gang
det sendes, og et bilde som ligger i samtalen, sendes med på nytt (fra cache) i alle senere runder. Utsnitt av én
innførsel (f.eks. 1 000 × 300 px ≈ 400 tokens) er langt billigere enn hele oppslaget.

## 4. Slik regnes kostnaden ut

`tokens × pris / 1 000 000` per kategori, summert. Eksempel (målt, én isolert blindlesning med Opus 5.5, 1-times cache):

| Kategori | Tokens | USD per million | USD |
|---|---:|---:|---:|
| Input | 6 | 4 | 0,000 |
| Cache-skriving 1 t | 19 366 | 8 | 0,155 |
| Cache-lesing | 6 970 | 0,20 | 0,001 |
| Output | 6 039 | 20 | 0,121 |
| **Sum** | | | **0,277** |

Claude Code rapporterte `total_cost_usd` 0,277126 for samme kjøring, altså samme tall.

## 5. Målte eksempler (anonymisert)

Fra to forskningsrunder i et privat slektsprosjekt (desember 2026). Listepris etter prisfila over; NOK med kurs
10,0457 (Norges Bank, 17.12.2026). Ikke abonnementsbelastning. Tallene viser størrelsesorden, ikke en fast pris.

| Oppgave | Modell | Nye inn | Cache read | Output | USD | NOK |
|---|---|---:|---:|---:|---:|---:|
| Én blindlesning av én kirkebokinnførsel (`claude -p`, isolert) | Opus 5.5 | 19 372 | 6 970 | 6 039 | 0,28 | 2,8 |
| To uavhengige blindlesninger av samme innførsel | Opus 5.5 | 38 712 | 13 940 | 12 851 | 0,57 | 5,7 |
| Avgrenset arkivsøk (skifteprotokoll, 24 bilder, 58 runder) | Sonnet 5.5 | 86 030 | 2 904 177 | 19 197 | 0,70 | 7,0 |
| Genealogisk identitetsvurdering (bare prosjektfiler) | Opus 5.5 | 92 771 | 543 871 | 34 062 | 1,25 | 12,6 |
| Fagfellevurdering (bare lesing) | Opus 5.5 | 50 443 | 88 802 | 16 399 | 0,60 | 6,0 |
| Forskningsrunde med 21 spesialistoppdrag (agentene alene) | Sonnet + Opus | 1 593 908 | 32 303 688 | 489 782 | 15,38 | 154,5 |
| Samme runde, forskningslederen (hovedøkta) | Opus 5.5 | 497 321 | 63 387 662 | 158 520 | 19,82 | 199,1 |
| Tidligere runde med 5 generelle agenter + 2 oppslag + pilot | Opus (+ Haiku) | 4 350 980 | 267 145 048 | 620 101 | 85,77 | 861,6 |

Den tidligere runden brukte generelle Opus-agenter som leste hele kirkebøker side for side; den senere brukte
spesialistagenter med smale oppdrag, Sonnet for arkivlesing og isolerte blindlesninger. Oppgavene var ulike, så
forskjellen er **ikke** en kontrollert effektivitetsgevinst.

## 6. Måle og følge med

- **`/usage`** i Claude Code: tokenbruk og beregnet kostnad for økten, og på abonnement bruksstolper og en oversikt
  over hva som teller mot grensene (også fordelt på skills og underagenter).
- **`scripts/agentbruk.py`** leser lokale transkripsjoner (starter ingen modellkall):

```sh
python3 scripts/agentbruk.py ~/.claude/projects/<prosjekt>/<økt>/subagents/agent-*.jsonl \
    --valuta NOK --kurs 10.05 --kurs-kilde "Norges Bank" --kurs-dato 2026-12-17 \
    --budsjett-usd 20 --format markdown
```

  Formatet avgjøres av innholdet: resultat-JSON fra `claude -p --output-format json` (kompakt eller med innrykk),
  eller JSONL-transkripsjoner (`*.jsonl`, `*.output`). Rapporten skiller **rapportert** kostnad (`total_cost_usd`),
  **estimert** listepris, **ukjent** pris (modell uten pris: summen merkes ufullstendig, aldri 0), kjent delsum og
  fullstendig total. `--format json` gir maskinlesbar utdata; `--format tekst` en enkel terminalrapport.
  `--fra/--til` (ISO-tid, UTC) avgrenser en økt i tid. Kurs uten `--kurs-kilde` merkes «manuell»; ingen kurs hentes fra nett.
- **En hel økt på én gang:** `python3 scripts/agentbruk.py --session ØKT-ID --valuta NOK --kurs 10.05 --format markdown`
  finner hovedøkta (`~/.claude/projects/<prosjekt>/<økt>.jsonl`) og underagentene (`<økt>/subagents/agent-*.jsonl`,
  med agenttype fra `.meta.json`) og viser kostnad per rolle (hovedagent, underagent) og per agenttype.
  Isolerte kjøringer (`claude -p`, f.eks. blindlesninger) har egne økter. De telles bare når du oppgir dem med
  `--tilknyttet FIL`; andre økter med overlappende tidsrom listes som «usikker tilknytning» og telles ikke, fordi
  samme tidsrom ikke beviser at de hører til økten. Øktens ID er navnet på `<økt>.jsonl` (uten endelsen); den nyeste fila i prosjektmappa er som regel den pågående økta.
- **Hovedøkt og underagenter** ligger i separate filer (`<økt>.jsonl` og `<økt>/subagents/agent-*.jsonl`). Mål begge.
  Ved overlapp telles hver `message.id` én gang i den første filen som inneholder meldingen etter tidsfiltrering.
  Rekkefølgen kan derfor påvirke fordelingen per fil. Resultat-JSON uten meldings-ID kan ikke avstemmes
  mot transkripsjoner. Velg én av de to for samme oppdrag. Ikke legg agenttallene oppå et `/usage`-beløp som allerede omfatter dem.
- **Hold transkripsjonene private.** De inneholder kildeutdrag, stier og øktinformasjon. Del bare summer.

## 6b. Hvorfor forskningslederen (hovedøkta) koster mest

I en målt forskningsrunde kostet hovedøkta 56 % av totalen (19,82 av 35,21 USD). Av hovedøktens kostnad var 64 %
cache-lesing: samtalen var i snitt ca. 314 000 tokens og ble lest på nytt i hver av 202 runder. Cache-skriving
med 1 times levetid (2 × input) og output stod for resten. Det er ikke enkeltoppgaver, men den voksende samtalen,
som driver kostnaden.

Tiltak som ikke svekker forskningskvaliteten:

1. **Ny økt per runde.** Avslutt med en statusfil (hva er gjort, hva gjenstår, filstier) og start neste runde i
   en ny økt som leser den. Alternativt `/compact` med en presis instruks når en del er ferdig.
2. **Ikke les bilder i hovedøkta.** La spesialistene lese originalbilder og utsnitt; hovedagenten kontrollerer
   bare avgjørende utsnitt.
3. **Korte agentrapporter.** Be agentene levere detaljer i en fil og et kort sammendrag i svaret; lange svar blir
   værende i hovedøktens kontekst resten av økten.
4. **Små verktøyutskrifter.** Begrens kommandoutskrift (`head`, `tail`, filtrering) og les bare relevante deler av
   filer.
5. **Færre, samlede runder.** Gjør uavhengige kall i samme runde, og unngå mange små statusrunder mens agenter arbeider.
6. **Hold blindlesning, fagfelle og dokumentasjon uendret.** Disse koster lite (under 1 USD per lesning eller
   vurdering i målingene) og skal ikke kuttes for å spare.

## 7. Budsjetter: veiledende og håndhevede

| Budsjett | Håndheves teknisk? |
|---|---|
| `--max-budget-usd` med `claude -p` | Ja, i print-modus: kjøringen stoppes når estimert forbruk når grensen (underagenter teller med; forbruket kan gå litt over grensen) |
| `--max-turns` med `claude -p` | Ja, i print-modus |
| Spend limit / usage credits på abonnement, organisasjons- og workspace-grenser i Console | Ja, av Anthropic (se Claude Code-dokumentasjonen) |
| Budsjett i en oppdragspakke eller prompt («maks 40 verktøykall», «ca. 4 USD») | **Nei**, veiledende. Agenten forsøker å holde det, men kan gå over |
| `agentbruk.py --budsjett…` | **Nei**, bare rapportering i etterkant |

**Slik leser du budsjettstatusen**

- **Innenfor** krever at alle filer har et brukbart prisgrunnlag og at høyeste estimat er innenfor grensen.
- **Overskredet** betyr at selv det laveste kjente beløpet overstiger grensen.
- **Kan ikke avgjøres** vises ellers, for eksempel når et prisintervall går på begge sider av grensen.

Ved en tom fil, avbrutt logg eller ukjent modell viser rapporten den kjente delsummen.
JSON-feltene `total_usd`, `total_valuta` (ved omregning) og `brukt_usd_høy` blir da `null`.
For både agentbudsjett og samlet dollarbudsjett betyr `overskredet: null` at status er uavklart.
Sjekk dette før du tolker `false` som innenfor. Feltet `avvik_usd` krever ett entydig totalbeløp.
Feltet `datatap` per fil viser om selve tokengrunnlaget er mangelfullt. Manglende modellpris
alene påvirker bare beløpene.

## 8. Prisfil og reproduserbarhet

Prisene ligger i `scripts/priser/anthropic-<dato>.json` (modell-ID, priser per million tokens for input, 5 min og 1 t
cache-skriving, cache-lesing og output, valuta, kontrolldato, kilde-URL, aliaser og hva som ikke er med).
`agentbruk.py` bruker den nyeste fila som standard; `--priser FIL` gjenskaper en eldre rapport med prisgrunnlaget den
ble laget med. Ved prisendring: legg til en ny fil med ny dato, ikke endre den gamle. Rapporten oppgir alltid
prisgrunnlaget (versjon, kontrolldato, kilde).

## 9. Kjente begrensninger

- Estimatet er API-listepris. Det sier ikke hva et abonnement faktisk belastes, og kan ikke omregnes til andel av
  en brukskvote.
- Fast mode, US-only inference, batch, verktøyavgifter og Haikus høye sats er ikke med (står i prisfila).
- `<synthetic>`-meldinger i transkripsjonene (ingen modellkall) telles ikke.
- Meldinger uten `message.id` telles hver for seg med advarsel; samme id på flere linjer (én per innholdsblokk, med lik
  `usage` og modell) telles én gang. Ved uenighet prises hver observasjon for seg.
  Laveste og høyeste pris avgrenser intervallet i kjent delsum. Summen merkes ufullstendig.
  Ved ukjent pris for et alternativ utelates hele den omstridte meldingen fra kjent delsum.
  Tokentabellen viser én hel observasjon med størst samlet tokenmengde fra første fil.
  Ulike modeller for samme ID vises samlet under «modellkonflikt».
- Formatert JSON leses i sin helhet (små filer); JSONL leses linje for linje.

## Mål én forskningsrunde fra riktig startpunkt

Kjør i rotmappa til et **betrodd** prosjekt. Begge kommandoer kjører Python-koden i `kode/personer.py`. Bruk samme fil og samme prosjekt gjennom runden. Start før første endring, også etter en separat revisjon.

```sh
verktoy="$HOME/.claude/skills/norsk-slektsforskning/scripts"
runde=$(mktemp -d)
python3 "$verktoy/rundemaaling.py" start "$runde/start.json"
# Gjennomfør forskningen. Bruk samme terminal og startfil ved slutt.
python3 "$verktoy/rundemaaling.py" slutt "$runde/start.json"
```

Legg til `--session ØKTID` på siste kommando for å hente modellrunder og listepris fra agentbruk.py for perioden i den valgte økta. Separate kjøringer og andre økter er ikke med. Tidsgrensene følger agentbruk.py og forutsetter UTC-stempler med millisekunder. Null betyr målt null. JSON-verdien `null` betyr ukjent eller manglende nevner. Startfilen inneholder avtrykk, skal behandles som privat og overskrives aldri. En ny sluttmåling inkluderer tiden fram til den kjøres.

`lagt_til` og `fjernet` teller rader per kildeklasse. En rad med samme innhold og ny klasse er ommerket. En fast EVT-ID i sjette felt gjør at tekstendringer også kan følges. En rad kan både endres og ommerkes. Uten fast ID vil en tekstendring vises som fjerning og tillegg. Pris per tilføyd S-rad måler dermed registreringsarbeid og sier lite om verdien av negative søk eller antall uavhengige bevis.
