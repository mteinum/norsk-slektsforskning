# Reserver bildeintervaller og følg agentbudsjett

Før delegering, sjekk overlapp, cache og budsjett. Registrer faktisk leste bilder separat fra oppslag og ventende jobber.

Fra roten av installasjonen i Codex eller Claude, prøv dette syntetiske eksemplet.

```bash
python3 scripts/forskningsleder.py examples/forskningsleder.json
```

Hovedagenten eier én lokal plan per prosjekt på macOS eller Linux. Bruk stabil serie-ID og inklusive bildeintervaller. Grense er antall samtidige oppdrag. Nytte er forskerens vurdering. Bruk samme ressursenhet for budsjett og brukt. Ledige oppdrag sorteres etter nytte per budsjettenhet. Sjekk prosjektets grenser og tjenestens tilgangsregler i tillegg.

Kopier eksemplet. Kjør med `--reserver ID` for å låse, lese på nytt og atomisk markere en planlagt jobb aktiv. Oppdater brukt, bilder og status etter kontrollpunkt. Ventende arbeid holder plassen til det er ferdig. Stopp-listen er en anbefaling til hovedagenten. Programmet starter eller stopper ingen prosesser. Cache viser tidligere oppslagsnøkler. Bekreft selve bildet i kildecachen før gjenbruk. Unike bildeposisjoner kan omfatte to opptak av samme side.
