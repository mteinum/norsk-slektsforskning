# Codex og ChatGPT

## Lokalt med Codex

Installer [Codex](https://developers.openai.com/codex/cli/), Git og Python 3.10+.
Legg én kopi av repoet i ~/.agents/skills/norsk-slektsforskning.
Installer prosjektrollene fra denne kopien, også etter git pull.

```sh
S="$HOME/.agents/skills/norsk-slektsforskning/scripts"
python3 "$S/installer-codex.py" plan --prosjekt .
python3 "$S/installer-codex.py" install --prosjekt .
python3 "$S/installer-codex.py" kontroller --prosjekt .
codex
```

Kjør i roten av det betrodde slektsprosjektet. Gjenta per prosjekt.
Start en ny økt etter installasjon. Plan skriver ingenting. Kontroller gir status 1
ved ventende endringer og 2 ved feil. Lokale endringer i TOML stopper installasjonen.
Eksisterende AGENTS.md beholdes. Sørg i så fall for at den viser til lokale
forskningsregler. Hvis bare CLAUDE.md finnes, får AGENTS.md en henvisning til den.
Ingen persondata kopieres til rollene. Hold private instruksjoner utenfor offentlige repoer.

## Forskningsrunde

> Bruk $norsk-slektsforskning. Les prosjektreglene og siste status.
> Velg ett åpent spørsmål om en avdød. Bruk norsk arkivar og fagfelle
> som underagenter hvis tilgjengelig. Vis kildene og neste oppslag.

Bruk [prosjektroller](https://developers.openai.com/codex/subagents/) fra .codex/agents.
Rollene arver modellvalg. Claude-feltene model, tools og disallowedTools er ikke
Codex-tillatelser. Roller uten Write ber om read-only. Behold prosjektets
tilgangsgrenser. Installer aldri Claude-tillatelser for å konfigurere Codex.
Ved manglende underagenter, bruk rollebeskrivelsene som sjekklister og opplys
om at uavhengig fagfelle mangler. Samme samtale gir ingen blindlesning.

## ChatGPT med GitHub

Gi tilgang til metode- og slektsrepoet i den aktuelle økten. Be ChatGPT lese
SKILL.md i metoderepoet, deretter AGENTS.md og siste status i slektsrepoet.
Avgrens oppdraget som over. Sjekk tilgjengelige verktøy i økten. Ikke anta at
lokale mapper, terminal, agenter eller nettleser følger GitHub-tilgangen.
Bruk tilgjengelige nettverktøy for åpne kilder og lokale utsnitt ved sperrer.
Følg alltid prosjektets personvern og krav til kilder.

## Kompatibilitet

Bruk aktiv [skillmappe](https://developers.openai.com/codex/skills/) som rot for
relative referanser. Claude-spesifikke kommandoer i eldre guider gjelder bare
Claude. Ikke kjør agentbruk.py på Codex-logger eller blindlesning.py les --kjor
som del av Codex-oppsettet. Registrer oppslag og gjenstående arbeid i status.
Bruk separat, uavhengig leser ved krav om blindlesning.

## Gotisk håndskrift fra Codex

Bruk Claude Opus 5.6 via Claude Code til gotisk håndskrift. Codex-rollen
`paleographer` arver øktens modell. Start derfor lesningen med `les` fra
forskningslederens økt. Bruk bare bilder som kan deles med Claude. Oppgi
hindringen hvis modellen eller tilgangen mangler.

Velg en ny mappe utenfor Git som `LES`. Kontroller modell, isolasjon og
kostnadsgrense i tørrkjøringen. `--kjor` sender bildene til Claude og kan
bruke abonnementskvote eller API-kreditt.

```sh
python3 "$S/blindlesning.py" forbered --bilde side.jpg --utsnitt 50,60,250,160 --antall 2 --ut "$LES"
python3 "$S/blindlesning.py" les "$LES" --modell claude-opus-5-6
python3 "$S/blindlesning.py" les "$LES" --modell claude-opus-5-6 --kjor
python3 "$S/blindlesning.py" sammenlign "$LES"
```

## Separat lesning med lokal Codex CLI

Bruk bare bilder som kan sendes til modellen. Krever ImageMagick og en innlogget
CLI med støtte for flaggene i tørrkjøringen. Velg en ny nøytral mappe utenfor Git.

```sh
python3 "$S/blindlesning.py" forbered --bilde side.jpg --utsnitt 50,60,250,160 --ut "$LES"
python3 "$S/blindlesning.py" codex "$LES"
python3 "$S/blindlesning.py" codex "$LES" --kjor
python3 "$S/blindlesning.py" sammenlign "$LES"
```

Sett LES til ønsket sti først. Bare --kjor starter modellkall. Det kan bruke kvote
og har ingen USD-grense. Hver leser får en ny arbeidsmappe og vedlagte bilder.
Verktøyet lagrer slutttekst og rapportert bruk uten hendelsesstrømmen.
Tidligere svar beholdes. En separat økt garanterer ikke blindhet. Codex får
ingen automatisk B2/B3-grad. Ved krav om uavhengig kontroll, bruk også fagfelle.
