# Følg avskrifter til opphav og prøv bortfall

Ved flere belegg for samme påstand, følg kildehenvisningene bakover og prøv hva som står igjen uten hvert opphav.

Fra roten av installasjonen i Codex eller Claude, prøv dette syntetiske eksemplet.

```bash
python3 scripts/kildeavhengighet.py examples/kildeavhengighet.json
```

Lag én fil per påstand. Bruk samme ID for et felles opphav som informant eller saksopplysning, også når to dokumenter er originale. Sett original til true bare ved selvstendig opphav for denne påstanden. Angi dokumenterte lenker i fra, hypoteser i mulig. Marker motbevis med motstrid. Manglende opphav teller aldri som en egen rot.

A, B og C har ett opphav. D står åpen. Uten-tabellen viser kilder med minst ett gjenværende sporbart opphav, også motstridende kilder. Ved blandet opphav må innholdet leses på nytt før vurdering. Overfør vurderingen manuelt til bevisvurdering.py. Ingen automatisk gradering.
