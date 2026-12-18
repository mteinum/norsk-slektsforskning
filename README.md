# norsk-slektsforskning

![Norsk slektsforskning – Fra arkiv til slektsbok. En linje knytter en kirkebok til et familieportrett og en gård.](assets/banner.jpg)

En [Claude Code](https://claude.com/claude-code)-skill for slektsforskning og eiendomshistorie i norske arkiver: Digitalarkivet, Nasjonalbiblioteket, Arkivportalen og DigitaltMuseum.

Skillen hjelper med å finne og kontrollere opplysninger i kirkebøker, folketellinger, panteregistre og pantebøker, tingbøker, skifte- og dødsfallsprotokoller, emigrantprotokoller, aviser, gravminner og fotografier. Den skiller mellom det kilden sier, det som er tolkning, og det som ikke er funnet, og lager rapport eller slektsbok (LaTeX, APA 7).

**Ny i Claude Code?** [Installer skillen](#installasjon), [prøv et oppdiktet eksempel](#prøv-ditt-første-oppdrag) eller [se hva de elleve agentene gjør](#hvilken-agent-trenger-du).

## Forutsetninger

**En vanlig Mac med Intel-prosessor eller Apple Silicon er det enkleste valget** hvis du vil bruke alle skriptene. Claude Code krever minst macOS 13 og 4 GB RAM på Mac. For store skannede kirkeboksider og samtidig arbeid i nettleseren anbefaler vi 16 GB RAM. Det er en praktisk anbefaling. Skillen krever ingen egen GPU. Sett av plass til lokale kildebilder og eventuelt en full TeX-installasjon.

På **Linux og Windows** kan du bruke Claude Code og Python-verktøyene. Kommandoene nedenfor er skrevet for macOS eller et Unix-skall, for eksempel WSL på Windows. Skriptene som bruker `sips` eller AppleScript, krever macOS. På andre plattformer kan du åpne arkivet i nettleseren og gi Claude et lokalt bilde av kilden.

### For å komme i gang

- Installer [Claude Code](https://code.claude.com/docs/en/setup), start `claude` i terminalen og logg inn. Du trenger internettilgang og en konto eller API-tilgang som gir tilgang til Claude Code.
- Installer [Git](https://git-scm.com/downloads) for å hente skillen med kommandoen nedenfor.
- Installer [Python 3](https://www.python.org/downloads/) for søkeverktøyene og agentinstallasjonen. Python 3.12 er testet. Skriptene bruker standardbiblioteket og trenger ingen ekstra pakker fra pip.

Kontroller at terminalen finner programmene. Hver kommando skal vise et versjonsnummer.

```sh
claude --version
git --version
python3 --version
```

### Tilleggsprogrammer etter oppgave

| Oppgave | Dette trenger du |
|---|---|
| Søke i Digitalarkivet med skallskriptene | Bash eller Zsh avhengig av skriptet, `curl` og Perl. Enkelte bildeskript bruker også `sips` på Mac. |
| Finne tekstlinjer og lage utsnitt med `scripts/linjeutsnitt.py` | [Tesseract OCR](https://tesseract-ocr.github.io/) og [ImageMagick 7](https://imagemagick.org/) med kommandoen `magick`. |
| Kjøre testene | Python 3 og Zsh. Testene bruker `zsh -n` for å sjekke skallskriptene. |
| Bygge slektsboka som PDF | Se oppsettet nedenfor. Du kan drive slektsforskning uten å installere LaTeX. |

### Trenger Claude tilgang til nettleseren?

**Nei.** Du kan bruke skillen og spesialistagentene uten å installere en nettleserutvidelse. Når du starter et arkivoppdrag med skillen, sjekker Claude hvilke verktøy som er tilgjengelige i samtalen. [Den lokale sjekken](scripts/nettleservalg.py) åpner ingen faner og endrer ingen innstillinger.

Til interaktive arkivsider foretrekker Claude en tillatt Claude in Chrome-tilkobling. AppleScript på Mac er et eget valg som krever at du har tillatt det og valgt en fane. Uten en tilgjengelig metode, eller hvis tilgangen blir avvist, ber Claude deg åpne siden selv. Vanlige søk i åpne arkiver kan fortsatt kjøres uten nettleserstyring.

**Prøv i Claude Code** etter at du har installert skillen.

> Bruk norsk-slektsforskning. Sjekk hvilken nettlesermetode du ville brukt til et arkivoppdrag og forklar hvorfor. Ikke åpne noen nettsider.

Sjekken kan vise at et verktøy finnes. Tilkoblingen blir først bekreftet når du bruker det. Vil du alltid åpne sidene selv, skriv «Bruk alltid manuell nettleser» i `lokal.md` i skillmappa. Vil du unngå alle nettoppslag, skriv «Bruk bare lokale filer».

**1. Åpne kilden selv** – enklest å prøve, også på en jobbmaskin uten utvidelser

Åpne kirkeboka i nettleseren. Hvis arkivets vilkår og arbeidsplassens regler tillater det, lagrer du et utsnitt som `side.jpg` i prosjektmappa. Ta vare på sidelenken og innførselsnummeret. Start Claude Code i mappa og skriv for eksempel følgende i samtalen.

> Les innførsel nr. 12 i side.jpg. Gjengi teksten slik den står, og merk usikre ord med [?]. Bruk bare bildet, uten nettsøk.

**2. La Claude navigere i Chrome** – valgfritt på en maskin der utvidelser er tillatt

Installer Anthropics [Claude in Chrome](https://chromewebstore.google.com/detail/claude/fcoeoabgfenejglbffodgkkbkcdhcgfn) fra Chrome Nettmarked. Du trenger et støttet Claude-abonnement direkte hos Anthropic og innlogging i Claude Code med `/login`. En API-nøkkel alene er ikke nok. Integrasjonen støttes ikke i WSL.

Start Claude Code fra prosjektmappa i terminalen med `claude --chrome`. Skriv `/chrome` i samtalen for å kontrollere tilkoblingen og se over tillatelsene. Prøv deretter et avgrenset oppdrag.

> Åpne Digitalarkivet i en ny fane og finn oversikten over skannede kirkebøker. Vis meg lenken og vent mens jeg velger et sogn.

Claude bruker nettleserens innloggede økter. Gi bare tilgang til nettstedene du trenger, og håndter innlogging og CAPTCHA selv. Se [Anthropics veiledning for Claude Code og Chrome](https://code.claude.com/docs/en/chrome).

**3. Kjøre JavaScript i en bestemt Chrome-fane på Mac** – for avansert bruk

[chrome-js.sh](scripts/chrome-js.sh) bruker AppleScript (`osascript`) og en fane-ID. Skriptet krever ingen Chrome-utvidelse, men forutsetter at nettleserstyring er tillatt. Bare denne metoden krever «Allow JavaScript from Apple Events» i Chrome. Slå av innstillingen etter bruk. På en administrert maskin bør du avklare dette med IT før du aktiverer det.

### For å bygge slektsboka

På Mac er full [MacTeX](https://www.tug.org/mactex/) et utgangspunkt. Byggeskriptet [lag.sh](assets/latex/lag.sh) bruker Zsh, Python 3, LuaLaTeX, latexmk, Biber, qpdf, Ghostscript og Poppler. Malen bruker blant annet `biblatex-apa` og skrifttypene EB Garamond, Source Sans Pro, TeX Gyre Pagella og TeX Gyre Heros.

Kjør denne sjekken i terminalen. Den skriver ut hvilke kommandoer som mangler i søkestien. Den kontrollerer ikke skrifter eller LaTeX-pakker.

```sh
for program in zsh python3 lualatex latexmk biber qpdf gs pdfinfo; do
  command -v "$program" >/dev/null || echo "Mangler $program"
done
```

Med [Homebrew](https://brew.sh/) på Mac kan du installere PDF-verktøyene utenfor TeX med `brew install qpdf ghostscript poppler`. For tekstgjenkjenning og bildeutsnitt kan du bruke `brew install tesseract imagemagick`.

## Installasjon

```sh
git clone https://github.com/mteinum/norsk-slektsforskning ~/.claude/skills/norsk-slektsforskning
```

## Fra første spørsmål til ferdig slektsbok

En **skill** er en samling instrukser og verktøy som lærer Claude en arbeidsmåte. Du kan bruke skillen alene til å planlegge et arkivsøk eller vurdere en kilde. For større oppgaver kan du installere elleve valgfrie **spesialistagenter**. Hver agent er en hjelper som arbeider i en egen kontekst med en avgrenset oppgave, egne instrukser og utvalgte verktøy.

Du skriver på norsk til Claude i prosjektmappa. Claude kan velge en passende agent ut fra spørsmålet ditt, eller du kan be om en bestemt agent ved navn. Du trenger bare å starte én samtale.

### Installer agentene i et prosjekt

Kjør kommandoene i **terminalen** etter at du har installert skillen. Her bruker vi `~/min-slekt`. Har du allerede en prosjektmappe, bytter du den ut i første linje.

```sh
prosjekt="$HOME/min-slekt"
mkdir -p "$prosjekt"
cd "$prosjekt"
python3 ~/.claude/skills/norsk-slektsforskning/scripts/installer-agenter.py plan --prosjekt .
```

`plan` viser hva som vil skje uten å endre filer. Første gang skal du se elleve agenter merket `ny`. Kjør så følgende i samme terminalvindu.

```sh
python3 ~/.claude/skills/norsk-slektsforskning/scripts/installer-agenter.py install --prosjekt .
claude
```

Agentene ligger nå i `.claude/agents/` i prosjektmappa. Neste gang holder det å gå til mappa med `cd ~/min-slekt` og starte `claude` der.

### Prøv ditt første oppdrag

Lim inn teksten under **i samtalen med Claude**. Du trenger ingen egne slektsdata eller arkivkonto for å prøve.

> Bruk evidence-reviewer til å vurdere dette oppdiktede eksempelet. Ved en dåp i 1846 står Ole Hansen som fadder. Barnets far heter Peder Hansen. En slektsbok kaller dem brødre og viser bare til dåpen. Hva taler for og imot at de var brødre? Hvilken kilde ville du undersøkt først? Svar kort, uten nettsøk eller filendringer.

Se etter `evidence-reviewer` i Claude Code mens oppdraget kjører. Et godt svar forklarer at dåpen viser hvem som var fadder. Felles etternavn og fadderskap alene avgjør ikke om mennene var brødre. Et skifte der begge er nevnt som sønner, kan gi sterkere belegg.

**Finner ikke Claude agenten?** Avslutt Claude Code og kjør dette i terminalen fra prosjektmappa.

```sh
pwd
python3 ~/.claude/skills/norsk-slektsforskning/scripts/installer-agenter.py status --prosjekt .
```

Sjekk at du står i riktig mappe. Hvis agentene står som `ny`, må du kjøre installasjonskommandoen der. Start deretter `claude` på nytt.

### Slik samarbeider agentene

Anta at du har funnet to personer med samme navn. Selv om navnet i kirkeboka er lett å lese, kan det være vanskelig å avgjøre hvem innførselen gjelder. Derfor skiller vi mellom **hva som står på siden**, **hvem det gjelder** og **hva kilden kan bevise**.

```mermaid
flowchart TD
    A["Du spør Claude om to innførsler gjelder samme person"] --> B["Arkivaren finner originalkildene"]
    B --> C["Paleografen leser håndskriften"]
    B --> D["Geografen undersøker bostedene"]
    C --> E["Genealogen sammenligner personene"]
    D --> E
    E --> F["Fagfellen prøver alternative forklaringer"]
    F --> G["Claude oppsummerer belegg og usikkerhet for deg"]
```

Dette er én mulig arbeidsflyt. Claude i hovedsamtalen er forskningsleder og samler svarene. Til en enkel oppgave holder det ofte med én agent. Hvert ekstra oppdrag bruker av Claude-kvoten din eller koster penger ved API-bruk.

Ved vanskelig håndskrift kan du be om to **blindlesninger**. Gi begge paleografene samme bilde med et nøytralt filnavn, uten å røpe forventet navn eller tidligere lesning. To lesninger kan avdekke en feiltolkning. De teller fortsatt som én historisk kilde.

### Hvilken agent trenger du?

Navnene i tabellen er de du kan bruke i samtalen. Klikk på et navn for å lese instruksene til agenten. Sonnet og Opus er Claude-modellene som er valgt som standard.

| Når du lurer på … | Agent | Modell |
|---|---|---|
| Hvor finner jeg dåpen, folketellingen eller skiftet i Norge? | [`norwegian-archivist`](agents/norwegian-archivist.md) | Sonnet |
| Hvordan følger jeg en familie gjennom svenske husforhør og flyttelister? | [`swedish-archivist`](agents/swedish-archivist.md) | Sonnet |
| Hva kan et fangekort fortelle om dommen og soningstiden? | [`war-historian`](agents/war-historian.md) | Opus |
| Gjengir to aviser den samme dødsannonsen eller reportasjen? | [`newspaper-researcher`](agents/newspaper-researcher.md) | Sonnet |
| Hva står det i den håndskrevne merknaden i margen? | [`paleographer`](agents/paleographer.md) | Opus |
| Er brudgommen i kirkeboka den samme personen som i folketellingen? | [`genealogist`](agents/genealogist.md) | Opus |
| Hvilken gård er dette, og hvilket sogn lå den i den gangen? | [`historical-geographer`](agents/historical-geographer.md) | Sonnet |
| Hva kan fotografens stempel, klærne og bygningene si om når bildet ble tatt? | [`photo-historian`](agents/photo-historian.md) | Sonnet |
| Hvilke bevis støtter slektskapet, og hva taler imot? | [`evidence-reviewer`](agents/evidence-reviewer.md) | Opus |
| Hvordan kan jeg fortelle historien uten å skjule usikkerheten? | [`book-editor`](agents/book-editor.md) | Sonnet |
| Stemmer datoene, kildehenvisningene og koblingene mellom personer og hendelser? | [`data-auditor`](agents/data-auditor.md) | Sonnet |

### Gå videre med en egen kilde

Legg et bilde av en historisk kirkebokside i prosjektmappa som `side.jpg`. Velg en innførsel om avdøde personer. Prøv deretter dette i Claude Code.

> Bruk paleographer til å lese den første hele innførselen på side.jpg. Gjengi skrivemåten i originalen og marker usikre ord med [?]. Forklar så teksten på moderne norsk. Vis meg resultatet før du går videre.

Ta vare på arkivlenken, sidetallet og originalbildet sammen med lesningen. Da kan du kontrollere funnet senere.

Les mer om [hvordan oppdrag fordeles](references/agent-workflows.md), [hvordan bevis vurderes](references/research-protocol.md) og [hvordan håndskrift leses](references/transcription.md).

## Egne eksempler og innstillinger

- **`lokal.md`** i skillmappa leses først hvis den finnes, og publiseres ikke (står i `.gitignore`). Legg egne eksempler og arbeidsvaner der.
- **`CLAUDE.md`** i prosjektmappa: hovedperson, steder og kilder for det konkrete prosjektet.
- **`bok-oppsett.tex`** i prosjektets `latex/`-mappe: navn, undertittel, forfatter, fotokreditt og omslag til boka. Se `assets/latex/bok-oppsett-eksempel.tex`.
- **`kilder_prosjekt.py`** i prosjektets `latex/`-mappe: egne kilderegler og referanser for slektsboka. Se `assets/latex/kilder_prosjekt-eksempel.py`.

## Innhold

- `SKILL.md`: fremgangsmåte, regler og erfaringer.
- `scripts/`: søk og nedlasting fra Digitalarkivet (én side om gangen, med pause), avissøk og utsnitt fra Nasjonalbiblioteket, og JavaScript i Chrome via AppleScript (macOS).
- `assets/`: eksempler på personsider og anetavle (oppdiktede personer) og en LaTeX-mal for slektsbok med A3-utbrett og omslag. Malen forventer data i `../kode` og må tilpasses.

## Hensyn

- Respekter vilkårene hos arkivene: ingen masseinnhenting, ingen omgåelse av sperrer eller innlogging.
- Bøker fra Nasjonalbiblioteket som bare er tilgjengelige i Norge, er for privat bruk og leses side for side.
- Hent ikke opplysninger om levende personer.

## Lisens

MIT, se `LICENSE`.

## Tester

Kjør fra skillmappa (ikke fra slektsprosjektet).

```sh
cd ~/.claude/skills/norsk-slektsforskning
python3 -m unittest discover -s tests -v
```

Testene sjekker syntaks i skriptene, arkivbestillingsregisteret, bevisvurderingen og at LaTeX-malen er stedsnøytral. For å sjekke at ingen familiedata har kommet inn i de generelle filene, legg navnene som skal sperres i `tests/sperreliste.local` (én per linje). Fila er ikke i git.

### Godkjenne den aktive Chrome-fanen (macOS)

I stedet for å finne en numerisk fane-ID kan du si til Claude at den får bruke fanen du har åpen (for eksempel Riksarkivets bildvisning etter at du har løst captcha). Claude kjører da

```
python3 scripts/nettleservalg.py --aktiv-fane --domener riksarkivet.se
```

som bare leser ID og vertsnavn for den aktive fanen (hele URL-en hentes ikke ut av Chrome), sjekker domenet mot oppdraget og holder ID-en i en midlertidig fil for økten. Lukker du fanen eller navigerer til et annet nettsted, stopper bruken. Manuell modus og eksplisitt `TAB` virker som før. Nettleserens sikkerhetsinnstillinger endres ikke; AppleScript krever at du selv har slått på «Allow JavaScript from Apple Events» i Chrome.
