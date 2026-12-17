# norsk-slektsforskning

En [Claude Code](https://claude.com/claude-code)-skill for slektsforskning og eiendomshistorie i norske arkiver: Digitalarkivet, Nasjonalbiblioteket, Arkivportalen og DigitaltMuseum.

Skillen hjelper med å finne og kontrollere opplysninger i kirkebøker, folketellinger, panteregistre og panteboker, tingbøker, skifte- og dødsfallsprotokoller, emigrantprotokoller, aviser, gravminner og fotografier. Den skiller mellom det kilden sier, det som er tolkning, og det som ikke er funnet, og lager rapport eller slektsbok (LaTeX, APA 7).

## Installasjon

```sh
git clone https://github.com/mteinum/norsk-slektsforskning ~/.claude/skills/norsk-slektsforskning
```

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
