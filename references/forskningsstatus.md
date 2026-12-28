# Avstem forskningsrunder, åpne spørsmål og Git-grener

Ved oppstart, sammenlign siste runde og uintegrerte grener. Lag et kontrollpunkt før overlevering og marker utdaterte vurderinger.

Fra roten av installasjonen i Codex eller Claude, prøv dette syntetiske eksemplet.

```bash
python3 scripts/forskningsstatus.py examples/forskningsstatus.json
```

Bevar historikken i en lokal registerfil. Før én vurdering per påstand og kilde med numerisk runde. Legg inn rapportenes bruk av vurderinger i referanser. Åpne spørsmål får neste og undersøkte intervaller føres i undersøkt. Kjør med `--prosjekt . --kontrollpunkt ny.json` i prosjektet etter git fetch. Bruk absolutt sti til skriptet. Lokale fjernreferanser sammenlignes mot HEAD. Les de listede rapportene før videre arbeid.

Kontrollpunktet inneholder både register og status og overskriver aldri tidligere filer. Bruk registerfeltet ved gjenopptak. `--modus konflikter` viser avvik. `--modus avslutt` returnerer 1 ved uavklarte avvik. Avstem manuelt før publisering. Ingen fritekst tolkes som en bindende vurdering.

## Før kontekstkomprimering

Bruk samme plan som i [forskningsleder](forskningsleder.md). Sett gjerne
`agent_id`, `arbeidsfil`, `lest` (inklusive intervaller) og `neste` i hvert
oppdrag. Lagre planen atomisk før kontrollpunktet tas. Bare felt i planen
blir med. Verktøyet leser ingen samtaler. Hold mappen utenfor Git.

I Claude Code kan du legge følgende innslag i lokale innstillinger under
`hooks.PreCompact` (behold eksisterende innslag). Bruk absolutte stier
til installasjonen og til riktig worktree. I andre klienter kan den samme
kommandoen kjøres manuelt ved hvert delmål.

```json
{
  "hooks": {
    "PreCompact": [{
      "hooks": [{
        "type": "command",
        "command": "python3 /sti/scripts/kontrollpunkt.py /prosjekt/plan.json /privat/punkter"
      }]
    }]
  }
}
```

Ved gjenopptak, sammenlign siste punkt med gjeldende plan og faktiske
agentstatuser. Ikke erstatt nyere arbeid med en eldre kopi.
