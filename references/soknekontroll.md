# Kontroller prestegjeld og sokn mot hendelsesår og sted

Kjør `python3 scripts/soknekontroll.py hendelser.json` før valg av kirkebok. Eksempel:

```json
[{"person":"P1","sted":"Tana","fylke":"Finnmark","aar":1850,"hendelse":"vielse","sokn":"Tana","prestegjeld":"Nesseby"}]
```

Sted og aar er påkrevd. Oppgi sokn, prestegjeld eller begge for sammenligning.
Bruk hendelsestypene fra [geografiverktøyet](geografi.md). Det begrensede [registeret](nordnorge.json) kan erstattes med `--register` i samme format.

- **samsvar** gjelder bare de oppgitte feltene i registeret.
- **avvik** betyr at minst ett felt avviker fra det entydige søkesporet.
- **kontroller** omfatter blant annet overlappende år, flere kandidater eller manglende vurderingsgrunnlag.
- **ukjent** betyr at stedet eller året faller utenfor dekningen.

Les kilde og merknad i kandidatlisten, særlig ved grenseendringer. Kontroller også bokas faktiske dekningsområde. Ingen persondata endres.
