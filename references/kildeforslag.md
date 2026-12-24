# Prioriter ubrukte kilder etter levetid, geografi og yrke

Kjør `python3 scripts/kildeforslag.py dekning.json` på en liste med profiler, enten fra persondekning eller skrevet direkte:

```json
[{"person":"P1","fra":1740,"til":1801,"sted":"Alta","fylke":"Finnmark","yrke":"fisker","dekning":{"skifte":{"status":"lest"}}}]
```

Bruk anslått levetid og ett relevant bosted. Gjenta ved flytting med tilpasset tidsrom og dekning. Kontroller siste bosted og dødsår før skiftesøk. Fylke og yrke er valgfrie. Utelatt dekning gir en startplan uten kunnskap om tidligere arbeid.

Reglene kombinerer utvalgte tellingsår og perioder med blant annet maritime yrker, gårdsdrift og nordnorske bosteder. Fylke styrer regionale regler. Stedet alene brukes ikke til å gjette fylke. Forslagene bekrefter verken bevaring, bosted gjennom hele perioden eller etnisk tilhørighet.

Poeng angir arbeidsrekkefølge. Grunnvekter på 3–7 justeres for avskrift (+5), delvis lest (+4), ulest (+2), ikke registrert (0) eller blokkert (−2). Leste typer utelates innen gjeldende plan. Oppdater planen ved nye spørsmål og utvidede kildeutvalg. Ingen nettverkstrafikk eller endring av bevisgrader.
