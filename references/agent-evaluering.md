# Evaluering av agentene

To typer evaluering:

| Type | Hva | Kostnad | Kjøres |
|---|---|---|---|
| **Kodebasert** | skriptene (hendelses-ID, slektskontroll, kildemodell) gir forventet resultat på syntetiske data | gratis | `python3 -m unittest tests.test_evaluering` ved hver endring |
| **Modellbasert** | en agent får et syntetisk tilfelle og skal komme til forventet konklusjon med riktig begrunnelse | koster tokens | manuelt, etter endring i agentdefinisjonene |

Tilfellene står i `tests/evaluering/tilfeller.json` (E01–E10, oppdiktede personer): to personer med samme
navn, feil farsnavn, motstridende fødselsår, to aviser med samme opphav, feilaktig identifisert fadder,
soldatnavn og patronymikon, usikkert slektskap, en feilaktig avkreftet hypotese, en korrekt avkreftet
hypotese og en feilaktig automatisk hendelses-ID. Hvert tilfelle har `materiale` (det agenten får) og
`forventet` (konklusjon og begrunnelse).

## Modellbasert kjøring

```
claude -p --agent <agent> --output-format json --max-budget-usd 1 "<materiale> Konkluder med status og begrunnelse."
```

Vurder svaret mot `forventet` på tre punkter: (1) riktig status (dokumentert … avkreftet), (2) begrunnelsen
nevner de avgjørende opplysningene, (3) ingen oppdiktede kilder. Mål forbruket med `scripts/agentbruk.py`.

**Forventet omfang før kjøring:** 8 modellbaserte tilfeller × 1 kjøring ≈ 8 kjøringer à 0,05–0,40 USD
(sonnet billigst, opus dyrest), totalt ca. 1–3 USD i listepris. Gjentatte kjøringer for å måle
variasjon (f.eks. 3 per tilfelle) tredobler dette. Rapporter omfanget og få godkjenning før en bredere
benchmark.

## Når et tilfelle feiler

Rett agentdefinisjonen (metode eller regler), ikke tilfellet. Legg til et nytt tilfelle når en ny feiltype
oppdages i praksis.
