# norsk-slektsforskning

![Norsk slektsforskning – Fra arkiv til slektsbok. En linje knytter en kirkebok til et familieportrett og en gård.](assets/banner.jpg)

En [Claude Code](https://claude.com/claude-code)-skill for slektsforskning og eiendomshistorie i norske arkiver: Digitalarkivet, Nasjonalbiblioteket, Arkivportalen og DigitaltMuseum.

Skillen hjelper med å finne og kontrollere opplysninger i kirkebøker, folketellinger, panteregistre og pantebøker, tingbøker, skifte- og dødsfallsprotokoller, emigrantprotokoller, aviser, gravminner og fotografier. Den skiller mellom det kilden sier, det som er tolkning, og det som ikke er funnet, og lager rapport eller slektsbok (LaTeX, APA 7).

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
| Styre en Chrome-fane med `scripts/chrome-js.sh` | macOS, Google Chrome og `osascript`. Bare denne arbeidsmåten krever at «Allow JavaScript from Apple Events» er aktivert i Chrome. Slå av innstillingen etter bruk. |
| Finne tekstlinjer og lage utsnitt med `scripts/linjeutsnitt.py` | [Tesseract OCR](https://tesseract-ocr.github.io/) og [ImageMagick 7](https://imagemagick.org/) med kommandoen `magick`. |
| Kjøre testene | Python 3 og Zsh. Testene bruker `zsh -n` for å sjekke skallskriptene. |
| Bygge slektsboka som PDF | Se oppsettet nedenfor. Du kan drive slektsforskning uten å installere LaTeX. |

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

## Spesialistagenter (Claude Code-subagenter)

Mappa `agents/` har elleve fagroller (arkivarer for Norge og Sverige, krigshistoriker, avisforsker, paleograf, genealog, historisk geograf, fotohistoriker, fagfelle, redaktør og datarevisor). Installer dem i et prosjekt:

```sh
cd ~/.claude/skills/norsk-slektsforskning
python3 scripts/installer-agenter.py plan    --prosjekt ~/mitt-prosjekt   # tørrkjøring
python3 scripts/installer-agenter.py install --prosjekt ~/mitt-prosjekt
```

Lokale endringer overskrives ikke. Se `references/agent-workflows.md`.

