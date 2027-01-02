# Skript for norsk slektsforskning

[Oppsett](#oppsett-og-nettleser) · [Digitalarkivet](#digitalarkivet) · [Nasjonalbiblioteket](#nasjonalbiblioteket) · [Andre arkiver](#andre-arkiver-og-bestillinger) · [Bilder og håndskrift](#bilder-og-håndskrift) · [Personer og steder](#personer-steder-og-slektskap) · [Kildekritikk](#kildekritikk) · [Kvalitetskontroll](#kvalitetskontroll) · [Forskningsrunder og rapporter](#forskningsrunder-og-rapporter)

**Vedlikehold:** Oppdater denne oversikten i samme commit når du legger til, endrer, flytter eller fjerner skript. Se [instruksjonene for bidragsytere](../AGENTS.md).

## Prøv to oppslag uten nett

Kjør fra roten av [norsk-slektsforskning](../README.md) med Python 3.10 eller nyere. Begge eksemplene skriver resultatet i terminalen.

```sh
python3 scripts/kirkekalender.py 1791 "3. Sønd: efter Paaske"
python3 scripts/personidentitet.py examples/personidentitet.json
```

Det første oppslaget gir **15. mai 1791**. Det andre sammenligner to oppdiktede personer. Heikki og Henrik kan være navnevarianter, men fødselsårene spriker, og bare Heikki har en registrert far. Se flere [eksempelfiler](../examples/).

I **ditt eget slektsprosjekt** kan du la `S` peke på skriptmappen. Eksemplene med `$S` kjøres fra prosjektmappen. Tilpass stien hvis du har valgt en annen plassering enn i [standardoppsettet for Codex](../README.md#start-med-codex).

```sh
S="$HOME/.agents/skills/norsk-slektsforskning/scripts"
python3 "$S/kvalitetskontroll.py" --help
```

Kjør Python-filer med `python3` og skallskript direkte. Bytt ut plassholdere som `KILDE` og `FIL` i tabellene med egne verdier. Argumenter i hakeparenteser er valgfrie. Flere av søkeskriptene kan tolke `--help` som et søkeord.

## Oppsett og nettleser

| Skript | Bruk |
| --- | --- |
| [nytt-prosjekt.py](nytt-prosjekt.py) | Viser planen for en ny mappe. Med `--opprett` lager det et lokalt Git-repo med mapper, arkivregister og Codex-roller. Velg `--claude` for Claude Code. |
| [installer-codex.py](installer-codex.py) | Installerer roller i `.codex/agents/` og oppretter `AGENTS.md` hvis den mangler. Bruk `plan`, `install` eller `kontroller` med `--prosjekt .`. [Codex-oppsett](../references/codex.md) |
| [installer-agenter.py](installer-agenter.py) | Installerer og oppdaterer [Claude Code-agenter](../references/agent-workflows.md). Bruk `status` og `diff` for å se lokale tilpasninger før oppdatering. |
| [installer-tillatelser.py](installer-tillatelser.py) | Viser [lokale Claude Code-regler](../references/tillatelser.md) med `plan --prosjekt .`. Bare `install` skriver til `.claude/settings.local.json`. |
| [nettleservalg.py](nettleservalg.py) | Velger manuell bruk, Claude in Chrome eller AppleScript ut fra oppgitte valg. Uten argumenter velges manuell bruk. Kan også kontrollere en godkjent fane og dens domene. |
| [chrome-js.sh](chrome-js.sh) | Kjører JavaScript i Chrome-fanen angitt med `TAB`. Krever macOS, Zsh og AppleScript. Bruk bare etter [godkjenning av fanen](../references/arkivtilgang.md#valgt-chrome-fane). |
| [nb-leser.sh](nb-leser.sh) | Blar i Nasjonalbibliotekets leser i Chrome-fanen angitt med `TAB` og tar skjermbilde av vinduet: `aapne URN SIDE`, `neste`, `forrige`, `etikett`, `bilde UT.png`. For vernede bøker der bildetjenesten svarer 403. Krever macOS, ImageMagick og skjermopptak-tillatelse. |

## Digitalarkivet

Start med et personsøk og bruk lenken fra treffet i `da-rec.sh`. Søket viser bare første resultatside. I første eksempel filtrerer du trefflisten lokalt på «Bergen». I det andre ber du Digitalarkivet om treff i folketellinger i Troms.

```sh
"$S/da-person.sh" "Ola" "Olsen" 1850 1880 "Bergen"
"$S/da-q.sh" 'firstname=Ola&lastname=Olsen&sc%5B%5D=ft&c%5B%5D=19'
```

| Skript | Argumenter | Hva du får |
| --- | --- | --- |
| [da-person.sh](da-person.sh) | `FORNAVN ETTERNAVN FRAÅR TILÅR [FILTER]` | Personposter med lenker. Det valgfrie regulære uttrykket filtrerer treffene lokalt. |
| [da-q.sh](da-q.sh) | `'PARAMETERE'` | Treff fra avansert personsøk, også folketellinger. Oppgi URL-kodede søkefelt uten innledende `?`. |
| [da-rec.sh](da-rec.sh) | `URL [URL ...]` | Personene i en kirkebokinnførsel eller husstanden i en folketelling. |
| [da-antall.sh](da-antall.sh) | `KILDE` | Anslår siste bildenummer ved å prøve visningssider. Søket har en øvre grense på 1999. |
| [da-dl.sh](da-dl.sh) | `KILDE FRA TIL [MAPPE]` | Lagrer et bildeintervall som JPEG med lengste side på høyst 1800 piksler. Standardmappe er `da-bilder/KILDE/`. [arkivbilde.py](arkivbilde.py) setter felles `~/.norsk-slektsforskning/STOPP` ved sperret visning eller HTTP 401/403/429/503. Også senere nettjobber stanser. Les årsaken med `cat ~/.norsk-slektsforskning/STOPP` fra valgfri mappe. Bare hovedagenten kan etter ventetid og avklart tilgang manuelt fjerne markøren. Ingen automatisk gjentakelse. |
| [da-full.sh](da-full.sh) | `KILDE BILDENR UT.jpg` | Henter ett bilde i full oppløsning fra den eldre visningen. |
| [nye-manifest.py](nye-manifest.py) | `POST-URL UT.json` | Lager en bildeoversikt fra en kirkebokpost og viser hvor de ulike listene i boka begynner. |
| [nye-img.sh](nye-img.sh) | `MANIFEST.json INDEKS BREDDE UT.jpg` | Henter ett bilde fra oversikten i ønsket pikselbredde. Standardlogg er `~/.norsk-slektsforskning/henting.jsonl`. For egen logg, sett fra prosjektroten `export SLEKT_HENTELOGG="$PWD/henting.jsonl"` før bildehenting. [arkivbilde.py](arkivbilde.py) og [arkivjobb.py](arkivjobb.py) legger til én lokal JSON-linje per lagret nedlasting med UTC, visning, bildenummer, fil-ID, SHA-256 og eventuell kilde-ID. Hold loggen privat. Henting dokumenterer ikke lesning. |
| [sjeleregister.py](sjeleregister.py) | `STED [STED …] --fra ÅR --til ÅR [--katalog FIL.json]` | Lager [søkelenker for sjeleregistre](../references/sjeleregister.md) med historiske betegnelser. Bare den lokale katalogen filtreres på år. |
| [sjoinnrullering.py](sjoinnrullering.py) | `DISTRIKT FRAÅR TILÅR [--patent NR] [--skip NAVN] [--militaer]` | Lager en [oppslagsplan for sjøfolk](../references/sjoinnrullering.md) med kataloglenker. Kontroller distrikt og ytterår i katalogen. |

Disse to Python-skriptene lager lenker uten å hente arkivsider. Prøv fra roten av repoet med et eksempelnummer for sjømannen.

```sh
python3 scripts/sjeleregister.py Tromsø Helgøy --fra 1760 --til 1775
python3 scripts/sjoinnrullering.py Tromsø 1890 1910 --patent 001A
```

I en visningslenke som `media.digitalarkivet.no/view/KILDE/BILDENR` er `KILDE` den numeriske kilde-ID-en. **Bildenummer starter på 1, manifestindeks på 0.** Les trykt side eller folio på selve bildet.

Skallskriptene bruker Zsh, bortsett fra `da-antall.sh` som bruker Bash. Søkeverktøyene bruker `curl` og Perl. `da-dl.sh` og `da-full.sh` krever `sips` på macOS. Hent ett bilde om gangen, vent minst seks sekunder mellom bilder og stopp ved sperre eller HTTP 503. Se [tilgang og bildenummer](../references/arkivtilgang.md). [arkivbilde.py](arkivbilde.py) venter automatisk minst seks sekunder fra siste svar mellom nettforespørsler for samme lokale bruker, også på tvers av prosesser. Test fra reporoten med `python3 -m unittest discover -s tests -p test_arkivpause.py`.

## Nasjonalbiblioteket

Søk først etter en avisartikkel. Ta vare på **ID** for avisnummeret og **side-URN** for siden du vil lese. Disse står i de to siste kolonnene i trefflisten.

```sh
python3 "$S/nb-avis-periode.py" 'åpent møte' 19000101 19001231 20
```

| Skript | Argumenter | Hva du får |
| --- | --- | --- |
| [nb-avis.py](nb-avis.py) | `'SØK' [MAKS]` eller `--side ID SIDE-URN ORD` | Finner avis, dato og side. Med `--side` får du tekstblokker med søkeordet og koordinatene deres. |
| [nb-avis-periode.py](nb-avis-periode.py) | `'SØK' FRA TIL [MAKS]` | Søker i aviser innenfor et tidsrom. Oppgi begge datoene som `ÅÅÅÅMMDD`. |
| [nb-treff.py](nb-treff.py) | `ID ORD` | Viser side-URN og korte tekstutdrag fra ett avisnummer. |
| [nb-alto-rundt.py](nb-alto-rundt.py) | `ID SIDE-URN ORD [RADIUS]` | Viser tekstlinjer rundt hvert treff i samme spalte. |
| [nb-omraade.py](nb-omraade.py) | `ID SIDE-URN X0 Y0 X1 Y1` | Viser tekstlinjer som begynner innenfor et valgt område. |
| [nb-crop.py](nb-crop.py) | `ID SIDE-URN X0 Y0 X1 Y1 UT.jpg [BREDDE]` | Lagrer området som et JPEG-utsnitt. Standardbredde er 1600 piksler. |
| [nb-bok-sok.py](nb-bok-sok.py) | `BOK-URN ORD [ORD ...]` | Viser bokas tilgangsstatus og sidenumrene der hvert søkeord forekommer. |

ALTO er formatet for maskinlest tekst med posisjoner på siden. Bruk koordinatene fra `nb-avis.py --side` til utsnitt. Øvre venstre hjørne er `X0 = HPOS` og `Y0 = VPOS`. Nedre høyre hjørne er `X1 = HPOS + W` og `Y1 = VPOS + H`.

Kontroller maskinlest tekst mot originalen. Les bøker side for side innenfor oppgitt tilgang. Ved tilgang «NB» brukes sidetallene til oppslag i Nasjonalbibliotekets lokaler.

## Andre arkiver og bestillinger

| Skript | Bruk |
| --- | --- |
| [arkivportalen-tre.py](arkivportalen-tre.py) | Viser katalogtreet under en arkivenhet, med perioder, klausuler og antall digitaliserte dokumenter. Oppgi postens `URN` og eventuelt hvor mange nivåer du vil se. |
| [nva-merkeregister.py](nva-merkeregister.py) | Henter fylkesvise PDF-er fra Fiskeridirektoratets historiske merkeregister for fiskefartøy. Bruk `FYLKE UTMAPPE [ÅR ...]`, for eksempel `finnmark register 1930`. |
| [dokumentspor.py](dokumentspor.py) | Foreslår bilag og arkivserier ut fra dokumenttype og henvisninger. Viser hvilke spor som allerede har en sak. [Eksempel](../examples/dokumentspor.json) |
| [arkivbestilling.py](arkivbestilling.py) | Før bestillinger med `REGISTER.csv init`, `add` og `set`. Bruk `list` for oversikt, `check` for kontroll og `na-check` for [utkast til Nasjonalarkivet](../references/na-utkast.md). |
| [arkivsvar.py](arkivsvar.py) | Viser saker med `--oversikt`. Leser [arkivsvar](../references/arkivsvar.md) fra en lokal Gmail-pakke, EML eller en egen IMAP-mappe. Importen er en tørrkjøring frem til du bruker `--lagre`. |

Ingen av verktøyene sender bestillinger eller e-post. Tekstuttrekk fra PDF-vedlegg bruker Poppler. Tekstgjenkjenning med `--ocr` bruker Tesseract. Både `arkivsvar.py` og `forskningsleder.py` bruker Unix-modulen `fcntl` og kan kjøres på macOS, Linux eller i WSL.

## Bilder og håndskrift

| Skript | Bruk |
| --- | --- |
| [arkivbilde.py](arkivbilde.py) | Felles nedlaster for Digitalarkivet. Kontrollerer bildeformat og oppgir blant annet fil-ID og SHA-256. Brukes av `da-dl.sh`, `da-full.sh`, `nye-img.sh` og `arkivjobb.py`. Alle fire deler én lokal ventekø per bruker på macOS/Linux. Låsen følger hele bildejobben og slippes ved avslutning. Prøv uten nett fra reporoten med `python3 -m unittest discover -s tests -p test_bildeko.py`. |
| [arkivjobb.py](arkivjobb.py) | Henter ett åpent bilde til `kildecache/` eller lager et lokalt utsnitt i `utsnitt/`. Krever absolutt prosjektsti og nye filnavn. |
| [kildecache.py](kildecache.py) | Lagrer kildefiler med nøkkel, metadata og kontrollsum. Oppgi mappen først, deretter `legg`, `finn` eller `kontroller`. For automatisk gjenbruk i [da-full.sh](da-full.sh) og [da-dl.sh](da-dl.sh), kjør `export SLEKT_KILDECACHE="$PWD/kildecache"` fra prosjektroten før henting. [arkivbilde.py](arkivbilde.py) skiller fullformat fra liten kopi, godtar eksisterende `da-KILDE-BILDE.jpg` som lokalt utgangspunkt og kontrollerer SHA-256 ved senere bruk. Ved aktiv cache kontrollerer da-dl.sh også eksisterende kopier. Flytt uregistrerte små kopier og skadde par ut for manuell kontroll. Prøv fra reporoten med `python3 -m unittest discover -s tests -p test_bildecache.py`. |
| [linjeutsnitt.py](linjeutsnitt.py) | Tar `SIDE.png UT.jpg MØNSTER [MØNSTER ...]`. Bruker Tesseract til å finne tekst og samler trefflinjene og eventuelt tabellhodet i ett bilde. |
| [blindlesning.py](blindlesning.py) | Klargjør nøytrale bilder, kontrollerer om de røper fasiten og sammenligner [uavhengige lesninger](../references/transcription.md) ord for ord. `forbered` lager to lesemapper hvis du ikke oppgir `--antall N`. Bruk `les` med Claude Opus 5.6 til gotisk håndskrift, [også fra Codex](../references/codex.md#gotisk-håndskrift-fra-codex). Både `codex` og `les` starter modellkall bare med `--kjor`. |
| [skriftproeve.py](skriftproeve.py) | Måler hvor ofte hver leser tyder kjente tegn riktig. Med bildebaner og Pillow kan `--plansje` lage et [leseark med separat fasit](../references/skriftproeve.md). [Eksempel](../examples/skriftproeve.json) |

Lokale utsnitt og klargjøring til blindlesning bruker ImageMagick 7 (`magick`). Har du allerede `kildecache/bok.json` fra `nye-manifest.py`, kan du hente bilde 6 og klippe ut én rad fra det. Kjør fra roten av slektsprosjektet.

```sh
python3 -I "$S/arkivjobb.py" "$(pwd -P)" hent bok.json 5 2400 side6.jpg
python3 -I "$S/arkivjobb.py" "$(pwd -P)" utsnitt side6.jpg 900x240+120+340 rad.jpg
```

## Personer, steder og slektskap

| Skript | Bruk |
| --- | --- |
| [historisk-geografi.py](historisk-geografi.py) | Foreslår sogn, arkivskapere og kildeserier for et sted og år i [Nord-Norge](../references/geografi.md). Prøv `--sted Seida --aar 1911 --hendelse fodsel`. |
| [soknekontroll.py](soknekontroll.py) | Sammenligner registrert sokn og prestegjeld med sted og hendelsesår. Kjør `python3 scripts/soknekontroll.py hendelser.json` med [hendelser i JSON-format](../references/soknekontroll.md). Ved overgangsår eller manglende dekning må du kontrollere kilden selv. |
| [kirkekalender.py](kirkekalender.py) | Regner om [kirkelige betegnelser](../references/kirkekalender.md) til datoer. Bruk `--dato ÅÅÅÅ-MM-DD` for motsatt oppslag eller `--aar ÅR --hele-aaret` for en årsliste. |
| [navnevarianter.py](navnevarianter.py) | Foreslår norske, svenske og finske søkeformer med `--navn`. Med `--kjede FIL.json` finner det manglende ledd i en [flytting på Nordkalotten](../references/nordkalotten.md). |
| [personidentitet.py](personidentitet.py) | Sammenligner to personer felt for felt og viser samsvar, mulige navnevarianter, avvik og manglende opplysninger. [Eksempel](../examples/personidentitet.json) |
| [folketellingsdekning.py](folketellingsdekning.py) | Leser personlisten i `kode/personer.py` og finner [folketellinger som bør undersøkes](../README.md#folketellingsdekning). Avgrens for eksempel med `--nr 4 --aar 1875 1891`. |
| [slektsveier.py](slektsveier.py) | Prøver alternative foreldreledd, finner felles aner og lager et Mermaid-diagram. Bare biologiske ledd teller i generasjonsavstanden. [Eksempel](../examples/slektsveier.json) |
| [skifteberegning.py](skifteberegning.py) | Trekker gjeld, arbeid og utgifter fra boet. Sammenligner utdelt arv med alternative arvelodder etter [reglene du oppgir](../references/skifteberegning.md). [Eksempel](../examples/skifteberegning.json) |

## Kildekritikk

| Skript | Bruk |
| --- | --- |
| [hendelses_id.py](hendelses_id.py) | Gir hendelser og kildehenvisninger [faste ID-er](../references/kildemodell.md). `PERSONER.py REGISTER.json` viser foreslåtte koblinger. `--skriv` oppdaterer registeret. |
| [kildeverifisering.py](kildeverifisering.py) | Kontrollerer [henvisninger](../references/kildeverifisering.md) mot katalogdata, bildenummer, manifest og lokale filer. Standard er lokal kontroll. `--metadata` slår opp én visning på nett. |
| [kildeavhengighet.py](kildeavhengighet.py) | Sporer avskrifter tilbake til felles opphav og viser hvilke kilder som gjenstår hvis ett opphav faller bort. [Eksempel](../examples/kildeavhengighet.json) |
| [litteraturkontroll.py](litteraturkontroll.py) | Finner den tidligste leste omtalen av en påstand, felles formuleringer og avvik i ulike utgaver. Skiller leste sider fra søketreff. [Eksempel](../examples/litteraturkontroll.json) |
| [hypotesetest.py](hypotesetest.py) | Rangerer oppslag etter hvor mange konkurrerende forklaringer de kan skille fra hverandre. Bruk `FIL.json --sak ID` med [forventet utfall per forklaring](../references/hypotesetest.md). |

## Kvalitetskontroll

Start med `kvalitetskontroll.py` for å kjøre alle tre kontrollene av personlisten. Du kan også kjøre dem hver for seg. [Veiledningen](../references/kvalitetskontroll.md) viser dataformatet og forklarer funnene.

**Bruk bare Python-filer du stoler på.** Skriptene som leser `personer.py`, kjører koden i filen. Alle tre kontrollene støtter også JSON. Filen kan inneholde en personliste eller et objekt med listen i feltet `P`.

```sh
python3 "$S/kvalitetskontroll.py" --personer eksport.json --format json
```

| Skript | Bruk |
| --- | --- |
| [kvalitetskontroll.py](kvalitetskontroll.py) | Samler funn fra kronologi, kilder og bevis. Leser `kode/personer.py` som standard. Med `--streng` gir også avvik og funn som krever manuell vurdering returkode 1. |
| [kronologikontroll.py](kronologikontroll.py) | Ser etter ugyldige datoer, motstridende livshendelser, uvanlig foreldrealder og korte intervaller mellom søskenfødsler. |
| [kildekonsistens.py](kildekonsistens.py) | Finner tomme kildefelt og uoverensstemmelser mellom boktype, folio, bildenummer, lenke og transkripsjon. |
| [beviskonsistens.py](beviskonsistens.py) | Sammenligner bevisgrad, identitetsgrad og status for samme påstand. Bruk `--rapport FIL` flere ganger for å sammenligne vurderinger. |
| [csvkontroll.py](csvkontroll.py) | Kontrollerer CSV-filer for blant annet kolonneantall, datoer, unike nøkler og referanser mellom filer. Bruk `FIL.csv --unik ID` eller `--spec REGLER.json`. |

### Hjelpemoduler for Python

| Modul | Bruk |
| --- | --- |
| [slektskontroll.py](slektskontroll.py) | `kontroller()` undersøker datoer, familierelasjoner og mulige dubletter. `betegnelse()` gir norsk slektskapsbetegnelse fra anenummer. |
| [kildemodell.py](kildemodell.py) | `observasjoner()` og `statistikk()` skiller mellom hendelser, henvisninger, observasjoner, dokumenter og opphav. |
| [bevisvurdering.py](bevisvurdering.py) | `valider()` sjekker [kildetype og begrunnelse](../references/bevisvurdering.md). `samlet()` gir den laveste graden av bevis og identitet. |

## Forskningsrunder og rapporter

Fordel bind med [forskningsleder.py](forskningsleder.py). Fra reporoten viser `python3 scripts/forskningsleder.py examples/bokfordeling.json` foreslått bokfordeling. Bruk samme valgfrie `bok` på alle deler av ett bind. Ved reservasjon beholder én agent bindet til aktive og ventende oppdrag er ferdige.


| Skript | Bruk |
| --- | --- |
| [arkivrunde.sh](arkivrunde.sh) | Starter Claude Code med [Sonnet i hovedøkta](../references/agent-workflows.md#modellvalg-ved-delegering). Tar `[PROSJEKT [CLAUDE-ARGUMENT ...]]` og bruker gjeldende mappe uten argumenter. Resten sendes videre til `claude`. |
| [slekt](../bin/slekt) | [Meny for prosjektmappa](../README.md#vis-en-meny-i-prosjektmappa-valgfritt). `start`, `forslag` og `opus` starter Claude Code. Uten modellkall: `status` (gren, siste statusfil og datakontroll), `todo [SØKEORD ...]` ([`todo.py`](todo.py)), `kontroll` (`kvalitetskontroll.py`), `bestillinger [STATUS]` (`arkivbestilling.py list` og `check`), `avslutt [REGISTER.json]` (streng kontroll før runden avsluttes, returnerer 1 ved feil), `kostnad [ØKT-ID]` (`agentbruk.py` for siste økt), `agenter [plan]` (`installer-agenter.py`) og `oppdater` (`git pull --ff-only` i skillmappa på `main`, deretter agentene). |
| [todo.py](todo.py) | Åpne oppgaver (`- [ ]`) i Markdown-filene som Git ikke ignorerer, og avsnitt uten avkryssingsbokser i `todo.md`. Argumenter: valgfrie søkeord, som alle må treffe. Kjøres fra prosjektroten: `python3 ~/.claude/skills/norsk-slektsforskning/scripts/todo.py skifte`. Skriver oppgavene gruppert etter fil og overskrift, med linjenummer og antall. |
| [forskningsstatus.py](forskningsstatus.py) | Finner siste vurdering per påstand, konflikter og utdaterte referanser. `--prosjekt .` viser også statusfiler og Git-grener som gjenstår å flette. [Eksempel](../examples/forskningsstatus.json) [kontrollpunkt.py](kontrollpunkt.py) tar vare på hele oppdragsplanen og status før komprimering. Fra reporoten skriver `python3 scripts/kontrollpunkt.py examples/forskningsleder.json "$(mktemp -d)"` stien til en ny privat JSON-fil. [Oppsett for automatisk lagring](../references/forskningsstatus.md). |
| [kildedekning.py](kildedekning.py) | Leser en [logg over sider eller bilder](../references/kildedekning.md). Viser dekning per spørsmål, uleste intervaller med `--hull` og første tilgjengelige intervall med `--neste-oppdrag`. |
| [persondekning.py](persondekning.py) | Grupperer [leselogger](../references/persondekning.md) per person og kildetype. «Lest» gjelder bare de registrerte intervallene. [Eksempel](../examples/persondekning.json) |
| [kildeforslag.py](kildeforslag.py) | Prioriterer [neste oppslag](../references/kildeforslag.md) etter levetid, sted, fylke, yrke og lesestatus. Bruk en enkel personprofil eller resultatet fra `persondekning.py`. |
| [forskningsleder.py](forskningsleder.py) | Foreslår oppdrag innenfor budsjettet og varsler om overlappende bildeintervaller. `--reserver ID` markerer oppdraget som aktivt i planfilen. [Eksempel](../examples/forskningsleder.json) Valgfrie `agentgrenser` trekker automatisk fra brukt og reservert budsjett per agent, også for flere oppdrag. Fra reporoten gir `python3 scripts/forskningsleder.py examples/agentgrenser.json` fem igjen og null ledig. `overbooket` viser agenter med for store aktive reservasjoner. Oppdater `brukt` med samme måleenhet i hele planen. Verktøyet sperrer nye reservasjoner, men avslutter ingen prosesser. |
| [oppdragspakke.py](oppdragspakke.py) | Oppretter en arbeidsmappe med `ny MAPPE --sporsmal "…"`. Legg til bilder, kilder og observasjoner med `bilde`, `kilde` og `observasjon`. |
| [forskningslogg.py](forskningslogg.py) | Kontrollerer og teller blant annet [kandidatfamilier](../references/familier.md), originalfunn og søk uten treff. `TIPS.csv --importer NY.json` merker eksterne tips som ukontrollerte. Fra reporoten viser `python3 scripts/forskningslogg.py examples/rettet-sok.json` én rettelse og null aktive negative søk. Legg til `rettelse` med ny ID, samme kilde, `erstatter`, `årsak`, `referanse` og `resultat`. [folketellingsdekning.py](folketellingsdekning.py) ser bort fra det tilbaketrukne søket. Før eventuelle nye treff separat. |
| [rundemaaling.py](rundemaaling.py) | Lagrer utgangspunktet med `start GRUNNLAG.json`. Etter endringene viser `slutt GRUNNLAG.json` hva som er endret i personlisten og kjører kvalitetskontrollen. |
| [agentbruk.py](agentbruk.py) | Beregner [tokenbruk og anslått kostnad](../references/costs-and-token-usage.md) fra lokale Claude Code-logger eller `--session ØKT-ID`. Bruker [prisfiler](priser/) og gjør ingen modellkall. |
| [forskningsrapport.py](forskningsrapport.py) | Lager en [rapport](../references/forskningsrapport.md) i en ny HTML- eller PDF-fil. Familieutgaven tar bare med poster merket `"familie": true`. `--maalgruppe fag` tar med alle. [Eksempel](../examples/forskningsrapport.json) |


[gjenoppta.py](gjenoppta.py) viser ventende og aktive oppdrag fra plan eller kontrollpunkt med feltene `versjon: 1` og `plan`. Fra reporoten viser `python3 scripts/gjenoppta.py examples/forskningsleder.json --avsluttet A` gjenstående intervaller. Oppgi bare bekreftet avsluttede jobber. Kun `lest: [[1,2]]` i et oppdrag teller som faktisk lesning. Verktøyet starter ingen prosesser.

Start en arkivrunde fra roten av repoet. Bytt ut `~/min-slekt` med din egen prosjektmappe. Kommandoen åpner en vanlig økt og bruker av kvoten din.

```sh
scripts/arkivrunde.sh ~/min-slekt "Bruk sparsom profil. Les siste status og foreslå neste oppslag."
```

Vis menyen fra roten av repoet. Kommandoen gjør ingen modellkall.

```sh
bin/slekt
```

Prøv begge trinnene under fra roten av repoet med en oppdiktet person. Velg et ledig filnavn for mellomresultatet.

```sh
python3 scripts/persondekning.py examples/persondekning.json > dekning.json
python3 scripts/kildeforslag.py dekning.json
```

Eksemplet prioriterer de uleste kirkebokbildene før sjøinnrullering. «Ikke registrert» betyr at loggen mangler opplysninger om kildetypen.

Prøv en familieutgave fra roten av dette repoet. Velg et ledig filnavn. HTML krever bare Python, mens PDF krever ReportLab.

```sh
python3 scripts/forskningsrapport.py examples/forskningsrapport.json --ut rapport.html
```
