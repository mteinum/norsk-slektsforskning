# norsk-slektsforskning

![Norsk slektsforskning – Fra arkiv til slektsbok. En linje knytter en kirkebok til et familieportrett og en gård.](assets/banner.jpg)

En [Claude Code](https://claude.com/claude-code)-skill for slektsforskning og eiendomshistorie i norske arkiver: Digitalarkivet, Nasjonalbiblioteket, Arkivportalen og DigitaltMuseum.

Skillen hjelper med å finne og kontrollere opplysninger i kirkebøker, folketellinger, panteregistre og panteboker, tingbøker, skifte- og dødsfallsprotokoller, emigrantprotokoller, aviser, gravminner og fotografier. Den skiller mellom det kilden sier, det som er tolkning, og det som ikke er funnet, og lager rapport eller slektsbok (LaTeX, APA 7).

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

```
python3 -m unittest discover -s tests -v
```

Testene sjekker syntaks i skriptene, arkivbestillingsregisteret, bevisvurderingen og at LaTeX-malen er stedsnøytral. For å sjekke at ingen familiedata har kommet inn i de generelle filene, legg navnene som skal sperres i `tests/sperreliste.local` (én per linje). Fila er ikke i git.

## Spesialistagenter (Claude Code-subagenter)

Mappa `agents/` har elleve fagroller (arkivarer for Norge og Sverige, krigshistoriker, avisforsker, paleograf, genealog, historisk geograf, fotohistoriker, fagfelle, redaktør og datarevisor). Installer dem i et prosjekt:

```
python3 scripts/installer-agenter.py plan    --prosjekt ~/mitt-prosjekt   # tørrkjøring
python3 scripts/installer-agenter.py install --prosjekt ~/mitt-prosjekt
```

Lokale endringer overskrives ikke. Se `references/agent-workflows.md`.

