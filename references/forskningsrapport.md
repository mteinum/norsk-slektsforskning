# Lag lesbare forskningsrapporter i HTML og PDF

Ved overlevering, lag en fagrapport eller en familieutgave med eksplisitt godkjente opplysninger. Kontroller resultatet før deling.

Fra roten av installasjonen i Codex eller Claude, prøv dette syntetiske eksemplet.

```bash
python3 scripts/forskningsrapport.py examples/forskningsrapport.json --ut rapport.html
```

Bruk én lokal fil per tema. Legg inn en kort tekst per observasjon i ønsket rekkefølge. Oppgi usikkerhet i selve teksten og før kilder med side eller folio. Feltene fra og til viser retningen mellom personer eller kilder. Hold dokumenterte og antatte forbindelser tydelig adskilt.

Standard er familieutgave med bare poster merket familie true. Godkjenningen må omfatte hele posten, også navn og ID-er. Gjennomgå manuelt. `--maalgruppe fag` tar med alt. Bruk `--ut ny.pdf` med ReportLab eller skriv ut HTML fra nettleser ved behov for utvidet tegnsett. Verktøyet leser bare den valgte filen, overskriver ingen rapport og publiserer ingenting.
