# norsk-slektsforskning

![Norsk slektsforskning – Fra arkiv til slektsbok. En linje knytter en kirkebok til et familieportrett og en gård.](assets/banner.jpg)

Et verktøysett for Codex og ChatGPT med støtte for Claude Code. Bruk det til slektsforskning og eiendomshistorie i norske arkiver: Digitalarkivet, Nasjonalbiblioteket, Arkivportalen og DigitaltMuseum.

Skillen hjelper med å finne og kontrollere opplysninger i kirkebøker, folketellinger, panteregistre og pantebøker, tingbøker, skifte- og dødsfallsprotokoller, emigrantprotokoller, aviser, gravminner og fotografier. Den skiller mellom det kilden sier, det som er tolkning, og det som ikke er funnet, og lager rapport eller slektsbok (LaTeX, APA 7).

## Velg Codex eller Claude Code

Begge bruker de samme skriptene, kildereglene og tretten rollene. Har du bare ett av abonnementene, bruker du det. Har du begge, kan du velge etter oppgave.

| Oppgave | Anbefalt valg |
|---|---|
| Arkivsøk, aviser, kart, datakontroll og boktekst | Den du har mest igjen av kvoten i. Vi har ikke sammenlignet dem på disse oppgavene. |
| Gotisk håndskrift | Claude Opus 5.6, direkte eller [startet fra Codex](references/codex.md#gotisk-håndskrift-fra-codex). Den ga best sammenhengende avskrift i [et lite forsøk](tests/evaluering/ollama/README.md#gotisk-håndskrift). |
| Ulik modell per agent uten eget oppsett | Claude Code. Der er [modellen valgt for hver agent](#spar-kvote-med-riktig-modell-per-agent). |
| Måling av tokens og kostnad med skriptene her | Claude Code. `agentbruk.py` leser ikke Codex-logger. |

**Spar Claude-kvote med begge:** La Codex lede arkivsøket, og send bare avgjørende håndskrift til Claude med `blindlesning.py`. Da bruker bare lesningene av Claude-kvoten. Ikke la begge endre de samme filene samtidig.

I Codex arver rollene modellen fra økta. Du kan velge en annen felles modell med [`default_subagent_model`](https://learn.chatgpt.com/docs/agent-configuration/subagents), men den gjelder også genealogen og fagfellen.

## Start med Codex

Installer [Codex CLI](https://developers.openai.com/codex/cli/), Python 3.10+ og Git.
Logg inn i Codex. Kjør følgende én gang for et nytt prosjekt.

```sh
mkdir -p ~/.agents/skills
git clone https://github.com/mteinum/norsk-slektsforskning.git ~/.agents/skills/norsk-slektsforskning
S="$HOME/.agents/skills/norsk-slektsforskning/scripts"
python3 "$S/nytt-prosjekt.py" ~/min-slekt --opprett
cd ~/min-slekt
codex
```

For et eksisterende prosjekt kjører du disse kommandoene i prosjektroten
etter at du har klonet metodebiblioteket som ovenfor.

```sh
S="$HOME/.agents/skills/norsk-slektsforskning/scripts"
python3 "$S/installer-codex.py" plan --prosjekt .
python3 "$S/installer-codex.py" install --prosjekt .
python3 "$S/installer-codex.py" kontroller --prosjekt .
```

Start en ny økt. Prøv «Bruk $norsk-slektsforskning. Les siste status og foreslå
det neste oppslaget som kan avklare en åpen hypotese.»

[Codex og ChatGPT med GitHub](references/codex.md) forklarer migrering,
prosjektregler, 13 spesialistroller og hvilke funksjoner som er plattformavhengige.
[Se rolleoversikten](#hvilken-agent-trenger-du). Testene krever også Zsh.

## Start med Claude Code

Installer [Claude Code](https://code.claude.com/docs/en/setup), Python 3.10+ og Git 2.28+.
Start `claude` én gang i terminalen og logg inn. Kjør deretter følgende én gang for et
nytt prosjekt. Kommandoene kan kjøres fra hvilken som helst mappe.

```sh
git clone https://github.com/mteinum/norsk-slektsforskning.git ~/.claude/skills/norsk-slektsforskning
S="$HOME/.claude/skills/norsk-slektsforskning/scripts"
python3 "$S/nytt-prosjekt.py" ~/min-slekt --opprett --claude
cd ~/min-slekt
claude
```

Skillen ligger nå i `~/.claude/skills/` og er tilgjengelig i alle prosjekter.
`nytt-prosjekt.py` lager prosjektmappa med `CLAUDE.md`, statusfil og de tretten
spesialistagentene i `.claude/agents/`. Neste gang går du til `~/min-slekt` og starter
`claude` der.

For et eksisterende prosjekt kjører du disse kommandoene i prosjektroten etter at du
har klonet skillen som ovenfor.

```sh
S="$HOME/.claude/skills/norsk-slektsforskning/scripts"
python3 "$S/installer-agenter.py" plan --prosjekt .
python3 "$S/installer-agenter.py" install --prosjekt .
```

Du trenger ikke skrive noe spesielt for å bruke skillen. Skriv på norsk om
slektsforskning, så henter Claude den selv. Du kan også starte med
`/norsk-slektsforskning` i samtalen. Prøv «Bruk norsk-slektsforskning. Les siste status
og foreslå det neste oppslaget som kan avklare en åpen hypotese.» Vil du prøve uten egne
data, kan du bruke [første oppdrag](#prøv-ditt-første-oppdrag).

Har du skillen fra før, se [hvordan du oppdaterer](#oppdater-skillen-agentene-og-tillatelsene).

### Få menyen når du åpner prosjektmappa (valgfritt)

Menyen `slekt` starter Claude med riktig modell og kjører kontroller som ikke bruker kvote.
Med [direnv](https://direnv.net/) vises den hver gang du går inn i prosjektmappa. På Mac
installerer du direnv med Homebrew og kobler det til Zsh. Gjør dette én gang.

```sh
brew install direnv
echo 'eval "$(direnv hook zsh)"' >> ~/.zshrc
```

Åpne et nytt terminalvindu, og kjør dette én gang i hvert prosjekt. Har du en `.envrc` fra
før, blir linjene lagt til nederst.

```sh
cd ~/min-slekt
cat >> .envrc <<'SLUTT'
PATH_add "$HOME/.claude/skills/norsk-slektsforskning/bin"
if has slekt; then slekt; fi
SLUTT
direnv allow
```

Nå vises menyen, og du kan skrive disse kommandoene i prosjektmappa:

- `slekt start` starter Claude med Sonnet.
- `slekt forslag` starter Claude og ber om tre forslag til neste oppslag.
- `slekt status` viser siste statusfil og datakontroll uten å bruke kvote.

[Se alle valgene i menyen](#vis-en-meny-i-prosjektmappa-valgfritt).

`.envrc` kjører kode når du går inn i mappa. Derfor må du godkjenne den med `direnv allow`
i hvert arbeidstre, og på nytt når den endres. `slekt status` kjører koden i
`kode/personer.py`, så bruk den bare i prosjekter du stoler på.

### Mer om oppsett og bruk

Detaljene nedenfor gjelder forutsetninger, nettleser, tillatelser og kostnader.

<details>
<summary>Mer om Claude Code: forutsetninger, nettleser, agenter, tillatelser og priser</summary>

## Forutsetninger

**En vanlig Mac med Intel-prosessor eller Apple Silicon er det enkleste valget** hvis du vil bruke alle skriptene. Claude Code krever minst macOS 13 og 4 GB RAM på Mac. For store skannede kirkeboksider og samtidig arbeid i nettleseren anbefaler vi 16 GB RAM. Det er en praktisk anbefaling. Skillen krever ingen egen GPU. Sett av plass til lokale kildebilder og eventuelt en full TeX-installasjon.

På **Linux og Windows** kan du bruke Claude Code og Python-verktøyene. Kommandoene nedenfor er skrevet for macOS eller et Unix-skall, for eksempel WSL på Windows. Skriptene som bruker `sips` eller AppleScript, krever macOS. På andre plattformer kan du åpne arkivet i nettleseren og gi Claude et lokalt bilde av kilden.

### For å komme i gang

- Installer [Claude Code](https://code.claude.com/docs/en/setup), start `claude` i terminalen og logg inn. Du trenger internettilgang og en konto eller API-tilgang som gir tilgang til Claude Code.
- Installer [Git](https://git-scm.com/downloads) for å hente skillen med kommandoen nedenfor.
- Installer [Python 3.10 eller nyere](https://www.python.org/downloads/) for søkeverktøyene og agentinstallasjonen. GitHub Actions kjører testene med Python 3.10, 3.11 og 3.15 på Linux. De fleste skriptene bruker bare standardbiblioteket. PDF-rapporter krever ReportLab, og leseark fra `skriftproeve.py` krever Pillow.

Kontroller at terminalen finner programmene. Hver kommando skal vise et versjonsnummer, og Python må være 3.10 eller nyere. Python fra Apples utviklerverktøy på Mac kan være eldre. Installer da en nyere versjon fra lenken over.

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
| Vise [menyen `slekt`](#få-menyen-når-du-åpner-prosjektmappa-valgfritt) når du går inn i prosjektmappa | Zsh og [direnv](https://direnv.net/). |
| Kjøre testene | Python 3.10+ og Zsh. Testene bruker `zsh -n` for å sjekke skallskriptene. |
| Bygge slektsboka som PDF | Se oppsettet nedenfor. Du kan drive slektsforskning uten å installere LaTeX. |

### Trenger Claude tilgang til nettleseren?

**Nei.** Du kan bruke skillen og spesialistagentene uten å installere en nettleserutvidelse. Når du starter et arkivoppdrag med skillen, sjekker Claude hvilke verktøy som er tilgjengelige i samtalen. [Den lokale sjekken](scripts/nettleservalg.py) åpner ingen faner og endrer ingen innstillinger.

Til interaktive arkivsider foretrekker Claude en tillatt Claude in Chrome-tilkobling. AppleScript på Mac er et eget valg som krever at du har tillatt det og valgt en fane. Uten en tilgjengelig metode, eller hvis tilgangen blir avvist, ber Claude deg åpne siden selv. Vanlige søk i åpne arkiver kan fortsatt kjøres uten nettleserstyring.

**Prøv i Claude Code** etter at du har installert skillen.

> Bruk norsk-slektsforskning. Sjekk hvilken nettlesermetode du ville brukt til et arkivoppdrag og forklar hvorfor. Ikke åpne noen nettsider.

Sjekken kan vise at et verktøy finnes. Tilkoblingen blir først bekreftet når du bruker det. Vil du alltid åpne sidene selv, skriv «Bruk alltid manuell nettleser» i `lokal.md` i skillmappa. Vil du unngå alle nettoppslag, skriv «Bruk bare lokale filer».

**Færre avbrudd under forskningen**

Vanlige åpne søk inngår når du ber om forskning på nett. Trenger du også Chrome, kan du velge en fane én gang for hele runden. På Mac kan du ha arkivet fremst når runden starter og skrive dette i Claude Code.

> Bruk åpne kilder på nett. Jeg godkjenner AppleScript for å lese i den aktive Chrome-fanen på nye.digitalarkivet.no gjennom hele denne forskningsrunden. Gjenbruk samme fane selv om jeg bytter vindu. Samle eventuelle andre tilgangsbehov i én melding.

Bare hovedagenten styrer fanen. Du kan trekke tillatelsen tilbake underveis. Ved lukket fane eller bytte til et domene utenfor godkjenningen stopper bruken.

Claude Codes egne verktøydialoger styres separat. Se `/permissions` hvis du stadig får spørsmål om samme verktøy. Du kan selv tillate `WebSearch` og velge enkeltverter som `WebFetch(domain:www.nb.no)` lokalt i prosjektet. En slik domeneregel kan også gi sandkassekommandoer nettverkstilgang til verten. Se [Anthropics veiledning om tillatelser](https://code.claude.com/docs/en/permissions). Skillen endrer ingen innstillinger.

**1. Åpne kilden selv** – enklest å prøve, også uten nettleserutvidelser

Åpne kirkeboka i nettleseren. Hvis arkivets vilkår tillater det, lagrer du et utsnitt som `side.jpg` i prosjektmappa. Ta vare på sidelenken og innførselsnummeret. Start Claude Code i mappa og skriv for eksempel følgende i samtalen.

> Les innførsel nr. 12 i side.jpg. Gjengi teksten slik den står, og merk usikre ord med [?]. Bruk bare bildet, uten nettsøk.

**2. La Claude navigere i Chrome** – valgfritt på en maskin der utvidelser er tillatt

Installer Anthropics [Claude in Chrome](https://chromewebstore.google.com/detail/claude/fcoeoabgfenejglbffodgkkbkcdhcgfn) fra Chrome Nettmarked. Du trenger et støttet Claude-abonnement direkte hos Anthropic og innlogging i Claude Code med `/login`. En API-nøkkel alene er ikke nok. Integrasjonen støttes ikke i WSL.

Start Claude Code fra prosjektmappa i terminalen med `claude --chrome`. Skriv `/chrome` i samtalen for å kontrollere tilkoblingen og se over tillatelsene. Prøv deretter et avgrenset oppdrag.

> Åpne Digitalarkivet i en ny fane og finn oversikten over skannede kirkebøker. Vis meg lenken og vent mens jeg velger et sogn.

Claude bruker nettleserens innloggede økter. Gi bare tilgang til nettstedene du trenger, og håndter innlogging og CAPTCHA selv. Se [Anthropics veiledning for Claude Code og Chrome](https://code.claude.com/docs/en/chrome).

**3. Kjøre JavaScript i en bestemt Chrome-fane på Mac** – for avansert bruk

[chrome-js.sh](scripts/chrome-js.sh) bruker AppleScript (`osascript`) og en fane-ID. Skriptet krever ingen Chrome-utvidelse, men forutsetter at nettleserstyring er tillatt. Bare denne metoden krever «Allow JavaScript from Apple Events» i Chrome. Slå av innstillingen etter bruk.

### For å bygge slektsboka

Du kan [lage anetabellen direkte fra persondata](references/anetabell.md) uten å bygge hele boka. Tabellen viser vurderingen av hver ekstra aneplass. Verktøyet kan også varsle om uforenlige opplysninger om foreldre og datoer.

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

Har du skillen fra før, se [hvordan du oppdaterer](#oppdater-skillen-agentene-og-tillatelsene).

## Fra første spørsmål til ferdig slektsbok

En **skill** er en samling instrukser og verktøy som lærer Claude en arbeidsmåte. Du kan bruke skillen alene til å planlegge et arkivsøk eller vurdere en kilde. For større oppgaver kan du installere tretten valgfrie **spesialistagenter**. Hver agent er en hjelper som arbeider i en egen kontekst med en avgrenset oppgave, egne instrukser og utvalgte verktøy.

Du skriver på norsk til Claude i prosjektmappa. Claude kan velge en passende agent ut fra spørsmålet ditt, eller du kan be om en bestemt agent ved navn. Du trenger bare å starte én samtale.

### Opprett et nytt prosjekt med én kommando

Har du Python 3.10 eller nyere og Git 2.28 eller nyere, kan du sette opp et nytt lokalt prosjekt fra terminalen. Velg et mappenavn som er ledig. Første kommando viser planen uten å skrive filer.

```sh
python3 ~/.claude/skills/norsk-slektsforskning/scripts/nytt-prosjekt.py ~/min-slekt
python3 ~/.claude/skills/norsk-slektsforskning/scripts/nytt-prosjekt.py ~/min-slekt --opprett --claude
cd ~/min-slekt
claude
```

Verktøyet oppretter et lokalt Git-repo med prosjektinstrukser, statusfil, tilgangsoversikt og bestillingsregister. Det installerer og kontrollerer agentene. En test sjekker at Git ignorerer nye filer i `privat/` og avviser sporede private filer uten et [eksplisitt manifest](references/privat-manifest.md). Den sjekker ikke innholdet i andre mapper. Oppsettet gjør ingen modellkall eller commits og oppretter ingen GitHub-kobling. Bokmaler settes opp separat.

Gå videre til [første oppdrag](#prøv-ditt-første-oppdrag). For et eksisterende prosjekt kan du installere bare agentene som beskrevet nedenfor.

### Installer agentene i et prosjekt

Kjør kommandoene i **terminalen** etter at du har installert skillen. Her bruker vi `~/min-slekt`. Har du allerede en prosjektmappe, bytter du den ut i første linje.

```sh
prosjekt="$HOME/min-slekt"
mkdir -p "$prosjekt"
cd "$prosjekt"
python3 ~/.claude/skills/norsk-slektsforskning/scripts/installer-agenter.py plan --prosjekt .
```

`plan` viser hva som vil skje uten å endre filer. Første gang skal du se tretten agenter merket `ny`. Kjør så følgende i samme terminalvindu.

```sh
python3 ~/.claude/skills/norsk-slektsforskning/scripts/installer-agenter.py install --prosjekt .
claude
```

Agentene ligger nå i `.claude/agents/` i prosjektmappa. Neste gang holder det å gå til mappa med `cd ~/min-slekt` og starte `claude` der.

### Færre godkjenninger i ett prosjekt (valgfritt)

Kjør fra prosjektmappa i en terminal. Les planen først. Velg bare prosjekter der du stoler på både skriptene og testkoden.

```sh
T="$HOME/.claude/skills/norsk-slektsforskning/scripts/installer-tillatelser.py"
python3 "$T" plan --prosjekt .
# Når du har sett gjennom reglene
python3 "$T" install --prosjekt .
python3 "$T" status --prosjekt .
python3 "$T" kontroller --prosjekt .
```

Bare `install` skriver til `.claude/settings.local.json`. Hold den utenfor Git. Gjenta i hvert prosjekt du vil bruke ordningen i. Start Claude Code på nytt og sjekk `/permissions`.

Du får nettsøk, utvalgte arkivverter, navngitte søkeskript, avgrenset bildearbeid og én testkommando. Chrome og innloggede økter trenger fortsatt eget samtykke. Se [regler, bildeeksempler og begrensninger](references/tillatelser.md).

### Oppdater skillen, agentene og tillatelsene

Agentene i et prosjekt er kopier og følger ikke med når du oppdaterer skillen. Avslutt pågående økter først, for agentene leser referansene direkte fra skillmappa. Kjør så dette fra prosjektmappa.

```sh
S="$HOME/.claude/skills/norsk-slektsforskning"
git -C "$S" pull --ff-only
python3 "$S/scripts/installer-agenter.py" diff --prosjekt .
# Når du har sett gjennom endringene
python3 "$S/scripts/installer-agenter.py" install --prosjekt .
python3 "$S/scripts/installer-agenter.py" kontroller --prosjekt .
```

Lokalt tilpassede agenter overskrives ikke. Gjenta i hvert prosjekt. Ligger `.claude/agents/` i Git, gjelder oppdateringen bare grenen du står på til den er flettet.

**Bruk samme skillmappe overalt.** Agentene og tillatelsesreglene inneholder den fulle stien til skillen. Peker de på hver sin kopi, passer ikke reglene, og Claude kan be om godkjenning eller få avslag når agentene kjører skript. Denne kommandoen skal bare vise én sti.

```sh
grep -rhoE --include='*.md' --include='settings*.json' '/[^ "`]*/norsk-slektsforskning/' .claude | sort | uniq -c
```

Ser du flere stier, installer agentene fra skillmappa du vil beholde. Kjør deretter `installer-tillatelser.py` fra samme mappe, [som beskrevet over](#færre-godkjenninger-i-ett-prosjekt-valgfritt). Gamle regler fjernes ikke automatisk. Fjern dem med `/permissions`. Tillatelsene dekker ikke alle skript agentene kan bruke, så Claude kan fortsatt spørre, for eksempel før `kvalitetskontroll.py`.

### Vis en meny i prosjektmappa (valgfritt)

Kommandoen [`slekt`](bin/slekt) viser hva du kan gjøre, og starter Claude med riktig modell.

| Kommando | Hva den gjør |
|---|---|
| `slekt` | Viser menyen. |
| `slekt start` | Starter Claude med Sonnet. |
| `slekt forslag` | Starter Claude med Sonnet, leser siste statusfil og foreslår tre oppslag. Du velger før søket starter. |
| `slekt opus` | Starter Claude med Opus når motstrid eller identitet skal avgjøres. |
| `slekt status` | Viser gren, siste statusfil og resultatet av datakontrollen. Bruker ikke kvote. |
| `slekt todo [SØKEORD]` | Viser alle åpne oppgaver i Markdown-filene i prosjektet. Bruker ikke kvote. |
| `slekt kontroll` | Kjører hele datakontrollen av `kode/personer.py`. Med `--streng` gir også avvik og funn som krever manuell vurdering returkode 1. |
| `slekt bestillinger` | Viser arkivbestillingene i `forskning/arkivbestillinger.csv` og kontrollerer registeret. Oppgi en status, for eksempel `Sendt`, for å vise bare de bestillingene. |
| `slekt avslutt` | Kjører streng datakontroll og kontroll av bestillingsregisteret før du avslutter en runde. Oppgi et forskningsregister, for eksempel `slekt avslutt forskning/register.json`, for også å sjekke uavklarte vurderinger. Returnerer 1 hvis en kontroll feiler. |
| `slekt kostnad` | Viser tokenbruk og anslått kostnad for siste Claude Code-økt i prosjektet. Oppgi en økt-ID for å velge en annen økt. |
| `slekt agenter` | Installerer eller oppdaterer agentene i `.claude/agents/` i prosjektroten. `slekt agenter plan` viser hva som vil skje, uten å endre filer. Lokalt tilpassede agenter overskrives ikke. |
| `slekt oppdater` | Henter siste versjon av skillen med `git pull --ff-only` og oppdaterer agentene. Stopper hvis skillmappa ikke står på `main` eller har lokale endringer. |

Bare `start`, `forslag` og `opus` bruker kvote. `status`, `kontroll` og `avslutt` kjører koden i `kode/personer.py`.

Du kan kjøre `~/.claude/skills/norsk-slektsforskning/bin/slekt` direkte. Med direnv [vises menyen automatisk](#få-menyen-når-du-åpner-prosjektmappa-valgfritt), og du kan skrive bare `slekt`.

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

Bruk **Claude Opus 5.6** til gotisk håndskrift, [også når du arbeider i Codex](references/codex.md#gotisk-håndskrift-fra-codex). Ved vanskelig eller avgjørende håndskrift skal to paleografer gjøre uavhengige **blindlesninger**. Gi begge samme bilde med et nøytralt filnavn, uten å røpe forventet navn eller tidligere lesning. To lesninger kan avdekke en feiltolkning. De teller fortsatt som én historisk kilde.

### Når du har lite igjen av Claude-kvoten

Start en ny samtale med Sonnet i hovedøkta. Skriptet går til prosjektmappa og kjører `claude --model sonnet`.

```sh
~/.claude/skills/norsk-slektsforskning/scripts/arkivrunde.sh ~/min-slekt
```

Fagagentene beholder [modellen sin](#spar-kvote-med-riktig-modell-per-agent). Lagre funnene og skriv `/clear` før du går videre til neste spørsmål, for hele samtalen leses på nytt i hvert trinn.

Prøv denne bestillingen med ditt eget spørsmål.

> Bruk sparsom profil. Finn ut hvor brudeparet bodde før vielsen. Les siste status og søkeloggen for dette paret. Velg det mest lovende oppslaget og bruk én arkivar om gangen. Stopp etter ti nye bilder eller ved en tilgangssperre. Oppgi hva som er lest og neste side. Vent med bok og kart.

Velg Sonnet i hovedsamtalen hvis du vil bruke den som forskningsleder. Profilen endrer ingen modellinnstillinger. Du kan be om et anslag i dollar, men det sier ikke hvor mye abonnementskvote du har igjen.

Ved avslutning av en forskningsrunde kontrollerer `data-auditor` endringene mot kildene og startpunktet. Det koster også tokens. Enkeltoppslag uten prosjektendringer kan besvares direkte. Se [arbeidsflyt og ressursbruk](references/agent-workflows.md).

Har du avisabonnement? I [veiledningen for avisarkiver](references/avisarkiver.md) finner du en mal for å registrere hvilke år og utgaver du har tilgang til. Du logger inn selv.

### Hvilken agent trenger du?

Navnene i tabellen er de du kan bruke i samtalen. Klikk på et navn for å lese instruksene til agenten. Sonnet og Opus er Claude-modellene som er valgt som standard.

| Når du lurer på … | Agent | Modell |
|---|---|---|
| Hvor finner jeg dåpen, folketellingen eller skiftet i Norge? | [`norwegian-archivist`](agents/norwegian-archivist.md) | Sonnet |
| Hvordan følger jeg en familie gjennom svenske husforhør og flyttelister? | [`swedish-archivist`](agents/swedish-archivist.md) | Sonnet |
| Hvordan finner jeg riktig finsk sogn og følger en familie i kirkebøkene? | [`finnish-archivist`](agents/finnish-archivist.md) · [Kildeguide](references/finnish-archives.md) | Sonnet |
| Hvordan kan jeg rekonstruere en søskenflokk eller kandidatfamilie? | [`family-reconstructor`](agents/family-reconstructor.md) | Sonnet |
| Hva kan et fangekort fortelle om dommen og soningstiden? | [`war-historian`](agents/war-historian.md) | Opus |
| Gjengir to aviser den samme dødsannonsen eller reportasjen? | [`newspaper-researcher`](agents/newspaper-researcher.md) | Sonnet |
| Hva står det i den håndskrevne merknaden i margen? | [`paleographer`](agents/paleographer.md) | Opus 5.6 |
| Er brudgommen i kirkeboka den samme personen som i folketellingen? | [`genealogist`](agents/genealogist.md) | Opus |
| Hvilken gård er dette, og hvilket sogn lå den i den gangen? | [`historical-geographer`](agents/historical-geographer.md) | Sonnet |
| Hva kan fotografens stempel, klærne og bygningene si om når bildet ble tatt? | [`photo-historian`](agents/photo-historian.md) | Sonnet |
| Hvilke bevis støtter slektskapet, og hva taler imot? | [`evidence-reviewer`](agents/evidence-reviewer.md) | Opus |
| Hvordan kan jeg fortelle historien uten å skjule usikkerheten? | [`book-editor`](agents/book-editor.md) | Sonnet |
| Stemmer datoene, kildehenvisningene og koblingene mellom personer og hendelser? | [`data-auditor`](agents/data-auditor.md) | Sonnet |

### Spar kvote med riktig modell per agent

Sonnet 5.6 koster halvparten av Opus 5.6 per token i alle priskategorier ([API-listepris](https://platform.claude.com/docs/en/about-claude/pricing), kontrollert 25.12.2026). Anthropic oppgir ikke hvordan dette regnes om til abonnementskvote.

| Hvor | Modell | Slik sparer du |
|---|---|---|
| Hovedøkta | Den du starter med | Start arkivrunder med Sonnet. Bruk Opus når motstrid eller identitet skal avgjøres. |
| Arkivarene, `newspaper-researcher`, `historical-geographer`, `photo-historian`, `family-reconstructor`, `book-editor` og `data-auditor` | Sonnet | Ikke overstyr til Opus. |
| `genealogist`, `evidence-reviewer` og `war-historian` | Opus | Behold modellen. Send korte utdrag i stedet for hele filer. |
| `paleographer` | Opus 5.6 | Behold modellen. Send utsnitt i stedet for hele oppslag. |
| `general-purpose`, som følger med Claude Code | Samme som hovedøkta | Bruk en fagagent, eller be om Sonnet. |

**Hovedøkta gir ofte størst besparelse.** I [en målt forskningsrunde](references/costs-and-token-usage.md#5-målte-eksempler-anonymisert) sto den for 19,82 av 35,21 USD. Med Sonnet i hovedøkta og samme tokenbruk ville runden kostet ca. 25,30 USD, altså 28 % mindre. Dette er et regnestykke, ikke en måling.

Du kan bestemme modellen på fire måter:

- **Hovedøkta:** Start med [`arkivrunde.sh`](scripts/arkivrunde.sh), eller bytt med `/model`.
- **Ett oppdrag:** Skriv for eksempel «Bruk norwegian-archivist med Sonnet». Modellen i selve kallet går foran agentens innstilling.
- **Én agent i prosjektet:** Endre `model:` i `.claude/agents/<navn>.md`. Installasjonsskriptet overskriver ikke endringen.
- **Agenter uten eget modellvalg:** Sett `CLAUDE_CODE_SUBAGENT_MODEL` [i prosjektets innstillinger](references/agent-workflows.md#modellvalg-ved-delegering).

Haiku er rimeligst, men er ikke valgt for noen fagrolle. Rutinekontroller kjøres som skript uten modellkall. Se hvilken modell en agent bruker med `/tasks`, og mål etterpå med [`agentbruk.py`](#kostnad-for-en-økt).

### Gå videre med en egen kilde

Legg et bilde av en historisk kirkebokside i prosjektmappa som `side.jpg`. Velg en innførsel om avdøde personer. Prøv deretter dette i Claude Code.

> Bruk paleographer til å lese den første hele innførselen på side.jpg. Gjengi skrivemåten i originalen og marker usikre ord med [?]. Forklar så teksten på moderne norsk. Vis meg resultatet før du går videre.

Ta vare på arkivlenken, sidetallet og originalbildet sammen med lesningen. Da kan du kontrollere funnet senere.

Les mer om [hvordan oppdrag fordeles](references/agent-workflows.md), [hvordan bevis vurderes](references/research-protocol.md) og [hvordan håndskrift leses](references/transcription.md).

### Tre hjelpeverktøy

Fra slektsprosjektet ditt kan du bruke den installerte kopien. Sett stien én gang i terminalen.

```sh
SKILL="$HOME/.claude/skills/norsk-slektsforskning"
```

#### Blindlesning

En paleograf skal kunne lese en innførsel uten å få vite hvilket navn du leter etter.
Du trenger ImageMagick 7 og et lokalt bilde. Legg ett forventet navn, sted eller årstall
per linje i `termer.txt` for lekkasjekontrollen. Hold fila utenfor lesemappene.

| Grad | Hvilken informasjon kunne leseren ha? |
|---|---|
| B0 | Forventet svar var kjent, eller kontrollen fant en lekkasje. |
| B1 | En nøytral instruks ble gitt i et eksisterende prosjekt. |
| B2 | Leseren hadde egen mappe, men brukerprofilen kan ha vært synlig. Streng isolasjon uten kontrolltermer gir også B2. |
| B3 | Leseren brukte streng isolasjon, og kontrollen fant ingen av de oppgitte termene. |

Vanlig abonnementsinnlogging gir høyst B2. B3 krever `--isolasjon streng` eller automatisk
valg av streng isolasjon med `ANTHROPIC_API_KEY`. Da brukes API-fakturering.
Les mer om [begrensningene ved blindlesning](references/transcription.md).

**Forbered og kontroller uten modellkall.** Kjør eksemplet fra mappa med `side.jpg` og
`termer.txt`. Tilpass utsnittet til bildet. Tallene angir venstre, øvre, høyre og nedre kant i piksler.

```sh
MAPPE=$(mktemp -d)
python3 "$SKILL/scripts/blindlesning.py" forbered --bilde side.jpg \
  --utsnitt 120,340,1800,600 --antall 2 --ut "$MAPPE" --forventet-fil termer.txt
python3 "$SKILL/scripts/blindlesning.py" kontroller "$MAPPE"
python3 "$SKILL/scripts/blindlesning.py" les "$MAPPE"
```

**Kjør bare når du er klar til å bruke kvote eller betale for API-kall.**
Sjekk isolasjon og budsjett i tørrkjøringen først. Med `--kjor` sendes bildene til Claude.
Sammenligningen etterpå bruker de lagrede svarene. To lesninger teller som én historisk kilde.

```sh
python3 "$SKILL/scripts/blindlesning.py" les "$MAPPE" --kjor
python3 "$SKILL/scripts/blindlesning.py" sammenlign "$MAPPE"
```

#### Kirkekalender

```sh
python3 "$SKILL/scripts/kirkekalender.py" 1791 "3. Sønd: efter Paaske"   # 1791-05-15
python3 "$SKILL/scripts/kirkekalender.py" --dato 1791-05-20            # store bededag
```

Datoen er utledet fra betegnelsen. Bevar den opprinnelige ordlyden i transkripsjonen.
Se [kalenderregler og kilder](references/kirkekalender.md).

#### Kostnad for en økt

Bytt ut `ØKT-ID` med din egen økt og eksempelkursen med ønsket antall kroner per dollar.

```sh
python3 "$SKILL/scripts/agentbruk.py" --session ØKT-ID --valuta NOK --kurs 10.05
```

Se [hva det koster](#hva-koster-det-å-bruke-denne-skillen) og [hvordan beregningen virker](references/costs-and-token-usage.md).

## Kontroll før du avslutter en runde

Ved `rundemaaling.py slutt` får du automatisk kontroll av datoer, kildehenvisninger og bevisgrader i `kvalitet.funn`. Du kan også kjøre kontrollen separat fra prosjektmappen. Bruk bare en **betrodd** Python-fil eller velg en JSON-eksport med `--personer`.

```bash
python3 ~/.claude/skills/norsk-slektsforskning/scripts/kvalitetskontroll.py
```

Får du for eksempel et avvik på «nr. 4/H2», sjekk den andre hendelsen for person 4 mot originalen. Verktøyene endrer ingen vurderinger. Se [enkeltverktøy, rapportformat og begrensninger](references/kvalitetskontroll.md).

## Hva koster det å bruke denne skillen?

**Selve skillen er gratis** (MIT-lisens). Du trenger tilgang til [Claude Code](https://code.claude.com/docs/en/overview), enten gjennom et abonnement (Pro, Max, Ultra, Team eller Enterprise, se [claude.com/pricing](https://claude.com/pricing)) eller med betaling per bruk gjennom Claude API. På abonnement betaler du en fast pris med en brukskvote; med API betaler du for hvert token. Arkivene skillen bruker (Digitalarkivet, Riksarkivet, Nasjonalbiblioteket) er gratis.

**Hva er et token?** Et token er en liten bit tekst (omtrent et kort ord eller en del av et ord). Claude måler alt den leser og skriver i tokens. **Bilder bruker også tokens:** et skannet kirkeboksoppslag i høy oppløsning kan koste opptil ca. 4 800 tokens hver gang det sendes. Et lite utsnitt av én innførsel koster bare noen hundre.

**Hvorfor kan lange økter bli dyre?** En agent som arbeider i mange trinn, sender hele samtalen på nytt i hvert trinn, også bildene den allerede har sett. Flere agenter som arbeider parallelt, har hver sin samtale. **Prompt caching** gjør gjentakelsene billigere: første gang skrives innholdet til en cache (*cache creation*, 1,25 eller 2 ganger prisen for vanlig input, etter om cachen varer 5 minutter eller 1 time), senere leses det derfra (*cache read*, ca. en tjuendedel av prisen).

**Et regneeksempel (målt):** én blindlesning av én kirkebokinnførsel med Claude Opus 5.5 brukte ca. 19 000 tokens skrevet til cache, 7 000 lest fra cache og 6 000 i svar. Med [API-listepris](https://platform.claude.com/docs/en/about-claude/pricing) blir det 19 366 × 8 + 6 970 × 0,20 + 6 039 × 20 = ca. 277 000 milliondeler av en dollar, altså **0,28 USD (ca. 2,80 kr)**.

| Oppgave (målt i et privat prosjekt, desember 2026) | Modell | USD | NOK |
|---|---|---:|---:|
| Én blindlesning av én innførsel | Opus 5.5 | 0,28 | 2,8 |
| To uavhengige blindlesninger | Opus 5.5 | 0,57 | 5,7 |
| Avgrenset arkivsøk (24 bilder) | Sonnet 5.5 | 0,70 | 7,0 |
| Genealogisk identitetsvurdering | Opus 5.5 | 1,25 | 12,6 |
| Fagfellevurdering | Opus 5.5 | 0,60 | 6,0 |
| Større forskningsrunde: 21 agentoppdrag + forskningslederen | Opus + Sonnet | 35,21 | 353,7 |

Beløpene er beregnet **API-listepris** (kurs 10,0457 NOK/USD, Norges Bank 17.12.2026), ikke hva et abonnement belastes. Hele tabellen med tokens, prisgrunnlag og forbehold står i [references/costs-and-token-usage.md](references/costs-and-token-usage.md).

**Følg med og sett grenser:**

- Skriv **`/usage`** i Claude Code. Der ser du forbruket i økten. På abonnement er *Estimated cost* et beregnet beløp, ikke regningen din.
- **`scripts/agentbruk.py`** regner ut tokens og kostnad fra lokale logger, også i kroner (`--valuta NOK --kurs …`). Det starter ingen nye modellkall.
- **`claude -p --max-budget-usd 5`** stopper en kjøring i print-modus ved et beløp. Budsjetter du skriver i en prompt («maks fem bilder»), er bare veiledende.

**Start forsiktig.** Begynn med ett lite, avgrenset oppdrag, for eksempel:

> Undersøk én person i én kirkebok. Les maksimalt fem bilder. Rapporter funnene før du utvider søket.

> Bruk maksimalt to spesialistagenter og rapporter estimert ressursbruk etter hvert oppdrag.

Se også arbeidsprofilene *sparsom*, *standard* og *grundig* i [agent-workflows.md](references/agent-workflows.md#arbeidsprofiler-og-ressursbruk).

## Egne eksempler og innstillinger

- **`lokal.md`** i skillmappa leses først hvis den finnes, og publiseres ikke (står i `.gitignore`). Legg egne eksempler og arbeidsvaner der.
- **`CLAUDE.md`** i prosjektmappa: hovedperson, steder og kilder for det konkrete prosjektet.
- **`bok-oppsett.tex`** i prosjektets `latex/`-mappe: navn, undertittel, forfatter, fotokreditt og omslag til boka. Se `assets/latex/bok-oppsett-eksempel.tex`.
- **`kilder_prosjekt.py`** i prosjektets `latex/`-mappe: egne kilderegler og referanser for slektsboka. Se `assets/latex/kilder_prosjekt-eksempel.py`.

</details>

## Innhold

- `SKILL.md`: fremgangsmåte, regler og erfaringer.
- [Oversikt over skriptene](scripts/README.md) med beskrivelser og kjøreeksempler for arkivsøk, bildeutsnitt, håndskrift, kildekritikk, kvalitetskontroll og rapporter.
- `CHANGELOG.md`: endringer per versjon.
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
cd ~/.agents/skills/norsk-slektsforskning
python3 -m unittest discover -s tests -v
```

Testene sjekker syntaks i skriptene, arkivbestillingsregisteret, bevisvurderingen og at LaTeX-malen er stedsnøytral. For å sjekke at ingen familiedata har kommet inn i de generelle filene, legg navnene som skal sperres i `tests/sperreliste.local` (én per linje). Fila er ikke i git.

### Godkjenne den aktive Chrome-fanen (macOS)

I stedet for å finne en numerisk fane-ID kan du si til Claude at den får bruke fanen du har åpen (for eksempel Riksarkivets bildvisning etter at du har løst captcha). Claude kjører da

```
python3 scripts/nettleservalg.py --aktiv-fane --domener riksarkivet.se
```

som bare leser ID og vertsnavn for den aktive fanen (hele URL-en hentes ikke ut av Chrome), sjekker domenet mot oppdraget og holder ID-en i en midlertidig fil for økten. Lukker du fanen eller navigerer til et annet nettsted, stopper bruken. Manuell modus og eksplisitt `TAB` virker som før. Nettleserens sikkerhetsinnstillinger endres ikke; AppleScript krever at du selv har slått på «Allow JavaScript from Apple Events» i Chrome.

## Når slektstreet har hull

Be family-reconstructor lage en kandidatfamilie med alternative forklaringer før du sammenligner med andre slektstrær. [Eksempler og kommandoer](references/familier.md) viser hvordan du kan føre et søk uten treff, importere eksterne tips og kontrollere om to kilder bygger på samme opplysning. [Bilder og tilgang](references/arkivtilgang.md) forklarer visninger og fanegodkjenning.

Bruk nøytral midlertidig mappe ved blindlesning. Prosjektstier kan røpe svaret. Standardmodus kan fortsatt laste brukerprofilen. Streng isolasjon krever egen API-nøkkel og kan koste penger.

## Folketellingsdekning

Hvilke tellinger bør du slå opp for en bestemt person? Kjør fra prosjektmappen med en **betrodd** `kode/personer.py`. Skriptet kjører Python-filen i en midlertidig arbeidsmappe. Det er ingen sikkerhetssandkasse.

```bash
SKILL="$HOME/.agents/skills/norsk-slektsforskning"
python3 "$SKILL/scripts/folketellingsdekning.py"
python3 "$SKILL/scripts/folketellingsdekning.py" --nr 4 --aar 1875 1891 --format oppdrag
```

Første kommando skriver en tabell for alle personer i `P`. Andre kommando lager en kort oppdragstekst for norsk arkivar. Den starter ingen agent. Bruk `--format json` for maskinlesbare rader og varsler eller `--personer STI` for en annen datafil. Rapporten bruker lokale numre og utelater navn.

Verktøyet sammenholder `liv` med referansedatoene for 1801, 1865, 1875, 1891, 1900, 1910 og 1920. Alder oppgis som intervall når bare året er kjent. Omtrentlige år brukes som anslag. Ved ukjent dødsår kan også sene tellinger foreslås. Sjekk levetid, innvandring og bosted før søk. Manglende fødselsår og kilder utenfor livsintervallet gir varsler.

| Status | Hva gjør jeg videre? |
|---|---|
| mangler | Sjekk tidligere oppdrag og søkelogg før nytt søk. |
| registrert | En S-rad nevner tellingen i kildefeltet. Kontroller at innførselen faktisk gjelder personen. |
| kontroller | Bare B- eller T-rader er registrert. Les originalen. |
| i logg | Originalen er loggført. Vurder om den skal inn i dataene. |
| uten treff / blokkert | Les søkeomfang og tilgangsmerknad før et nytt forsøk. |
| avstem | Avklar avvik eller motstridende resultater. |

Gjenkjenner blant annet «FT 1891», «Folketelling 1875» og «FT 1910/1920» i hendelsens tredje felt. En omtale i fritekst teller ikke. Statusene beskriver kildebruken og avgjør verken identitet eller fravær.

Med `--logg forskning/ft.json` kan du bruke en [forskningslogg](references/familier.md) med to ekstra felt. Bruk én rad per søk og merk de aktuelle radene med lokalt nummer og tellingsår. Eksempel med oppdiktede data:

```json
[{"id":"FT-A","type":"negativt","nr":4,"ft_år":1891,"kilde":"FT 1891","søkt":"krets 2","omfang":"husliste 1–5","hull":"resten av kretsen","forventning":"mulig bosted"}]
```

Oppdragene omfatter statusene mangler, kontroller og avstem. Begrens med `--nr` og `--aar` før du sender et oppdrag til en agent.
