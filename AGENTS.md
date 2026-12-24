# Vedlikehold av norsk-slektsforskning

Når du legger til, endrer, flytter, gir nytt navn til eller fjerner skript i `scripts/`, skal du oppdatere [scripts/README.md](scripts/README.md) i samme commit.

- Plasser hvert skript i riktig seksjon med relativ lenke, formål, argumenter og forventet resultat. Oppdater eller fjern foreldede oppføringer og lenker.
- Vis et kjørbart eksempel for nye eller endrede grensesnitt. Bruk oppdiktede data og angi hvilken mappe kommandoen kjøres fra.
- Før commit, sammenlign endringene i `scripts/` med oversikten, kontroller lenkene og prøv eksemplene som kan kjøres lokalt.

## Arbeidsflyt for Codex og Claude Code

Disse reglene gjelder vedlikehold av dette repoet. De gjelder også når du
endrer dokumentasjon, agentinstruksjoner eller selve skillen.

1. Les `CONTRIBUTING.md` før endringer. Start fra oppdatert `main` og bruk
   en egen arbeidsgren per oppgave. Aldri push direkte til `main`.
2. Følg reglene om skriptoversikten ovenfor. Bruk syntetiske testdata og
   kontroller faglige påstander mot originalkilder. Hold private data utenfor
   repoet, CI, samtaler i GitHub og testlogger.
3. Kjør relevante tester før commit. Kjør hele suiten fra repoets rot med
   `python3 -m unittest discover -s tests -v` før PR. Oppgi feil, manglende
   verktøy og relevante tester som ble hoppet over.
4. Opprett PR mot `main` med utfylt mal fra `.github/PULL_REQUEST_TEMPLATE.md`.
   Beskriv KI-bruk, egen kontroll og konsekvenser for eksisterende prosjekter.
5. Følg GitHub Actions på siste commit. Rett feil på samme gren og kontroller
   den nye kjøringen. Ikke svekk, hopp over eller deaktiver kontroller for å
   få grønn CI. Hvis tilgang eller tjenester blokkerer, oppgi konkret hva
   som gjenstår. Ikke oppgi en kontroll som bestått uten resultat.
6. Vent på eksplisitt beskjed fra vedlikeholderen før fletting. Ikke aktiver
   automatisk fletting. Ved godkjent fletting, kontroller siste commit,
   påkrevde sjekker og åpne kommentarer før squash merge.
