# Lokale tillatelser for arkivarbeid

Bruk [installer-tillatelser.py](../scripts/installer-tillatelser.py) manuelt fra terminalen. Kjør fra et klarert prosjekt med en fast, betrodd installasjon av skriptene. Bruk samme skriptmappe som agentene. Å flytte eller bytte kopien krever gjennomgang av gamle absolutte stier. Stier med mellomrom og spesialtegn avvises.

```sh
S="$HOME/.claude/skills/norsk-slektsforskning/scripts"
python3 "$S/installer-tillatelser.py" plan --prosjekt .
```

| Kommando | Hva den gjør |
|---|---|
| plan (standard) | Viser foreslåtte tillegg og strengere regler som beholdes. |
| install | Legger bare til manglende regler i prosjektets lokale fil. Gjentatt kjøring uten endringer skriver ingenting. |
| status | Viser hvilke profilregler som finnes og mangler. |
| kontroller | Returnerer 1 ved mangler, 0 når profilen er dekket eller strengere regler er beholdt. Feil gir 2. |

Verktøyet leser prosjektets `.claude/settings.json` og `.claude/settings.local.json`. Det beholder øvrige JSON-felter og alle eksisterende regler. Det nekter å skrive gjennom symbolske lenker eller til en Git-sporet lokal fil. Legg `.claude/settings.local.json` i prosjektets `.gitignore` hvis den ikke allerede er ignorert. Ta vare på planen hvis du senere vil fjerne tilleggene med `/permissions`. Ingen gamle regler fjernes automatisk.

## Hva godkjenner jeg?

- WebSearch og WebFetch for de eksakte vertene i planen, blant annet Digitalarkivet, NB, Arkivportalen, HisKi, Finna og Riksarkivet. En domeneregel kan også gi kommandoer i sandkassen nettverkstilgang til verten.
- Navngitte skript med full sti og variable argumenter for søk i Digitalarkivet og NB, kirkekalenderen og bildejobbene nedenfor. Oppdateringer på samme sti omfattes også.
- `python3 -m unittest discover -s tests` kjører prosjektets testkode. Bruk bare i prosjekter med betrodd kode.
- Det legges inn spørsmål for vanlig git push, også med git-flagg foran push, og redigering av prosjektets to innstillingsfiler. En eksisterende sperre har fortsatt forrang. Bash-mønstre dekker ikke alle måter å utføre en handling på.

Ingen generell tillatelse til Bash, Python, curl, ImageMagick, Chrome eller AppleScript. Samtykke for en valgt fane eller innlogget tjeneste gis for runden i samtalen. Sending, kontoopprettelse, betaling og publisering krever uttrykkelig godkjenning etter arbeidsinstruksen. Dette er ikke tekniske sperrer i alle verktøy.

Kontrollen sammenligner profilregler i de to prosjektfilene. Den gjenkjenner direkte treff, sperrer for hele verktøy og domenemønstre. Den kan ikke beregne alle overlappende regler, globale valg, hooks, bedriftsregler eller nettleserdialoger. Kontroller faktisk tilgang i Claude Code med `/permissions`. Se [regler](https://code.claude.com/docs/en/permissions) og [innstillingsfiler](https://code.claude.com/docs/en/settings).

## Hent ett bilde og lag et utsnitt

Bruk [arkivjobb.py](../scripts/arkivjobb.py) fra prosjektroten. Et eksisterende, lovlig hentet manifest fra `nye-manifest.py` skal ligge i `kildecache/bok.json`. Eksemplet velger indeks 5, altså bilde 6. Bruk den absolutte prosjektstien og skriptstien som vises av `status` i agentkommandoer.

```sh
python3 -I "$S/arkivjobb.py" "$(pwd -P)" hent bok.json 5 2400 side6.jpg
python3 -I "$S/arkivjobb.py" "$(pwd -P)" utsnitt side6.jpg 900x240+120+340 rad.jpg
```

Første kommando skriver `kildecache/side6.jpg`. Kontroller visuelt at bildet er riktig. Vent minst seks sekunder mellom arkivoppslag og stopp ved avslag. Andre kommando trenger ImageMagick 7 og skriver `utsnitt/rad.jpg`. Bruk enkle filnavn uten kataloger. Ingen overskriving. Respekter prosjektets regler for private bilder og Git.
